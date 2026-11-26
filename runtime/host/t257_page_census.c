/* T257 / M3: first-touch census of the guest arena on the AArch64 host bench (qemu-aarch64).
 *
 * After the arena is mapped, the image loaded and the imports patched, t257_begin() makes the whole
 * arena PROT_NONE.  The first read and the first write to every 4 KiB page fault once; the SIGSEGV
 * handler records the kind (from the ESR record of the signal frame, or inferred when it is
 * missing), PC, LR, order and thread, then opens the page just enough (R after a read, RW after a
 * write) and returns, so the access is retried.  Nothing is copied or zeroed: contents are intact.
 *
 * Kernel accesses to the arena would fail with EFAULT instead of faulting, so read()/write() are
 * wrapped (-Wl,--wrap=read,--wrap=write): data goes through a bounce buffer copied in user space,
 * which records those pages with an explicit I/O context.  memset is wrapped as well (DC ZVA, below).
 * QEMU must run without FEAT_MOPS (-cpu neoverse-n2): the CPY and SET instructions on a protected page also fault inside QEMU.  Faults outside the arena are passed to
 * the previous handler.  Only the host bench links this file; the NRO and its arena are untouched. */
#define _GNU_SOURCE
#include "t257_page_census.h"
#include "lift_guest_arena.h"
#include <errno.h>
#include <fcntl.h>
#include <pthread.h>
#include <signal.h>
#include <stdarg.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/mman.h>
#include <sys/syscall.h>
#include <time.h>
#include <ucontext.h>
#include <unistd.h>

extern uint8_t *guest;

#define PAGE ((uint64_t)1 << T257_PAGE_SHIFT)
enum { ST_R = 1, ST_W = 2, ST_GR = 4, ST_GW = 8, ST_INFER = 16 };

typedef struct {
    uint64_t pc, lr, seq;
    uint32_t tid;
    uint8_t ctx, pad[3];
} T257First;

typedef struct { /* snapshot record, 64 bytes */
    uint32_t page;
    uint8_t state, ctx_r, ctx_w, pad;
    uint64_t pc_r, lr_r, seq_r, pc_w, lr_w, seq_w;
    uint32_t tid_r, tid_w;
} T257Record;

static uint8_t *g_base;
static uint64_t g_size, g_pages;
static uint8_t *g_st;
static T257First *g_first_r, *g_first_w;
static volatile int g_on;
static int g_no_esr; /* T257_NO_ESR=1: ignore the syndrome to exercise the inference path */
static uint64_t g_seq, g_faults, g_esr_seen, g_esr_missing, g_inferred_wo;
static struct sigaction g_prev;
static char g_dir[512];
static int g_log = -1;
static __thread volatile uint8_t tl_ctx; /* volatile: the stores around memcpy must not be elided */
static __thread uint32_t tl_tid;
static __thread uint64_t tl_last_page = ~0ull, tl_last_pc;
static uint64_t g_t0_ns;

static uint64_t now_ns(void) {
    struct timespec ts;
    clock_gettime(CLOCK_MONOTONIC, &ts);
    return (uint64_t)ts.tv_sec * 1000000000ull + (uint64_t)ts.tv_nsec;
}

/* AArch64 signal frame: records {magic,size} in uc_mcontext.__reserved; ESR_MAGIC carries the
 * syndrome.  Data aborts (EC 0x24/0x25) report WnR in bit 6.  Returns 1 write, 0 read, -1 unknown. */
static int esr_write(const ucontext_t *uc) {
    const uint8_t *p = (const uint8_t *)uc->uc_mcontext.__reserved;
    const size_t cap = sizeof uc->uc_mcontext.__reserved;
    for (size_t off = 0; off + 8 <= cap;) {
        uint32_t magic, size;
        memcpy(&magic, p + off, 4);
        memcpy(&size, p + off + 4, 4);
        if (!magic || size < 8 || off + size > cap) break;
        if (magic == 0x45535201u && size >= 16) {
            uint64_t esr;
            memcpy(&esr, p + off + 8, 8);
            uint32_t ec = (uint32_t)(esr >> 26) & 0x3fu;
            if (ec == 0x24u || ec == 0x25u) return (int)((esr >> 6) & 1u);
            return -1;
        }
        off += size;
    }
    return -1;
}

static void note_first(T257First *f, uint64_t pc, uint64_t lr) {
    if (!tl_tid) tl_tid = (uint32_t)syscall(SYS_gettid);
    f->pc = pc;
    f->lr = lr;
    f->tid = tl_tid;
    f->ctx = tl_ctx;
    __atomic_store_n(&f->seq, __atomic_add_fetch(&g_seq, 1, __ATOMIC_RELAXED), __ATOMIC_RELEASE);
}

static void apply_prot(uint64_t page) {
    for (int i = 0; i < 4; i++) {
        uint8_t st = __atomic_load_n(&g_st[page], __ATOMIC_ACQUIRE);
        int prot = (st & ST_GW) ? PROT_READ | PROT_WRITE : (st & ST_GR) ? PROT_READ : PROT_NONE;
        mprotect(g_base + page * PAGE, PAGE, prot);
        if (__atomic_load_n(&g_st[page], __ATOMIC_ACQUIRE) == st) return; /* a racing upgrade re-applies */
    }
}

static void chain(int sig, siginfo_t *si, void *ctx) {
    if (g_prev.sa_flags & SA_SIGINFO) {
        if (g_prev.sa_sigaction) { g_prev.sa_sigaction(sig, si, ctx); return; }
    } else if (g_prev.sa_handler != SIG_DFL && g_prev.sa_handler != SIG_IGN) {
        g_prev.sa_handler(sig);
        return;
    }
    signal(sig, SIG_DFL); /* default action when the faulting access is retried */
}

static void on_segv(int sig, siginfo_t *si, void *ctx) {
    uintptr_t a = (uintptr_t)si->si_addr, b = (uintptr_t)g_base;
    if (!g_st || a < b || a - b >= g_size) { chain(sig, si, ctx); return; }
    const int saved_errno = errno;
    ucontext_t *uc = (ucontext_t *)ctx;
    const uint64_t page = (a - b) >> T257_PAGE_SHIFT, pc = uc->uc_mcontext.pc, lr = uc->uc_mcontext.regs[30];
    if (!__atomic_load_n(&g_on, __ATOMIC_ACQUIRE)) { /* stopped: open without recording */
        __atomic_fetch_or(&g_st[page], ST_GR | ST_GW, __ATOMIC_ACQ_REL);
        apply_prot(page);
        errno = saved_errno;
        return;
    }
    __atomic_add_fetch(&g_faults, 1, __ATOMIC_RELAXED);
    int w = g_no_esr ? -1 : esr_write(uc);
    const int inferred = w < 0;
    uint8_t st = __atomic_load_n(&g_st[page], __ATOMIC_ACQUIRE);
    if (w >= 0) {
        __atomic_add_fetch(&g_esr_seen, 1, __ATOMIC_RELAXED);
    } else {
        __atomic_add_fetch(&g_esr_missing, 1, __ATOMIC_RELAXED);
        /* Without a syndrome: a fault on a page already open for reading must be a write.  When the
         * same thread faults again at the same PC on the page it has just opened, the first fault was
         * that write, not a read: withdraw the inferred read. */
        w = (st & ST_GR) ? 1 : 0;
        if (w && (st & ST_INFER) && tl_last_page == page && tl_last_pc == pc) {
            __atomic_fetch_and(&g_st[page], (uint8_t)~(ST_R | ST_INFER), __ATOMIC_ACQ_REL);
            __atomic_add_fetch(&g_inferred_wo, 1, __ATOMIC_RELAXED);
        }
    }
    if (w) {
        uint8_t old = __atomic_fetch_or(&g_st[page], ST_W | ST_GR | ST_GW, __ATOMIC_ACQ_REL);
        if (!(old & ST_W)) note_first(&g_first_w[page], pc, lr);
    } else {
        uint8_t flag = ST_R | ST_GR | (inferred ? ST_INFER : 0);
        uint8_t old = __atomic_fetch_or(&g_st[page], flag, __ATOMIC_ACQ_REL);
        if (!(old & ST_R)) note_first(&g_first_r[page], pc, lr);
    }
    tl_last_page = page;
    tl_last_pc = pc;
    apply_prot(page);
    errno = saved_errno;
}

static void logf_line(const char *fmt, ...) __attribute__((format(printf, 1, 2)));
static void logf_line(const char *fmt, ...) {
    char line[768];
    va_list ap;
    va_start(ap, fmt);
    int n = vsnprintf(line, sizeof line, fmt, ap);
    va_end(ap);
    if (n < 0) return;
    if ((size_t)n >= sizeof line) n = (int)sizeof line - 1;
    if (g_log >= 0) (void)!write(g_log, line, (size_t)n);
    (void)!write(STDOUT_FILENO, line, (size_t)n);
}

void t257_totals(T257Totals *t) {
    memset(t, 0, sizeof *t);
    t->faults = __atomic_load_n(&g_faults, __ATOMIC_RELAXED);
    t->esr_seen = __atomic_load_n(&g_esr_seen, __ATOMIC_RELAXED);
    t->esr_missing = __atomic_load_n(&g_esr_missing, __ATOMIC_RELAXED);
    t->inferred_write_only = __atomic_load_n(&g_inferred_wo, __ATOMIC_RELAXED);
    for (uint64_t p = 0; g_st && p < g_pages; p++) {
        uint8_t s = __atomic_load_n(&g_st[p], __ATOMIC_RELAXED);
        if (s & ST_R) t->reads++;
        if (s & ST_W) t->writes++;
        if (s & (ST_R | ST_W)) {
            t->touched++;
            if (((s & ST_R) && g_first_r[p].ctx) || ((s & ST_W) && g_first_w[p].ctx)) t->io_pages++;
        }
    }
}

int t257_active(void) { return g_st != NULL && __atomic_load_n(&g_on, __ATOMIC_ACQUIRE); }

int t257_begin_range(uint8_t *base, uint64_t size, const char *dir) {
    if (g_st || !base || !size || (size & (PAGE - 1)) || ((uintptr_t)base & (PAGE - 1))) return -EINVAL;
    snprintf(g_dir, sizeof g_dir, "%s", dir ? dir : ".");
    char path[600];
    snprintf(path, sizeof path, "%s/census.log", g_dir);
    g_log = open(path, O_WRONLY | O_CREAT | O_APPEND | O_CLOEXEC, 0644);
    g_pages = size >> T257_PAGE_SHIFT;
    { const char *e = getenv("T257_NO_ESR"); g_no_esr = e && *e == '1'; }
    void *st = mmap(NULL, g_pages, PROT_READ | PROT_WRITE, MAP_PRIVATE | MAP_ANONYMOUS | MAP_NORESERVE, -1, 0);
    void *fr = mmap(NULL, g_pages * sizeof(T257First), PROT_READ | PROT_WRITE, MAP_PRIVATE | MAP_ANONYMOUS | MAP_NORESERVE, -1, 0);
    void *fw = mmap(NULL, g_pages * sizeof(T257First), PROT_READ | PROT_WRITE, MAP_PRIVATE | MAP_ANONYMOUS | MAP_NORESERVE, -1, 0);
    if (st == MAP_FAILED || fr == MAP_FAILED || fw == MAP_FAILED) return -ENOMEM;
    g_first_r = fr;
    g_first_w = fw;
    g_base = base;
    g_size = size;
    struct sigaction sa;
    memset(&sa, 0, sizeof sa);
    sa.sa_sigaction = on_segv;
    sa.sa_flags = SA_SIGINFO | SA_RESTART;
    sigemptyset(&sa.sa_mask);
    if (sigaction(SIGSEGV, &sa, &g_prev)) return -errno;
    __atomic_store_n(&g_st, (uint8_t *)st, __ATOMIC_RELEASE);
    g_t0_ns = now_ns();
    __atomic_store_n(&g_on, 1, __ATOMIC_RELEASE);
    if (mprotect(base, size, PROT_NONE)) {
        int e = errno;
        __atomic_store_n(&g_on, 0, __ATOMIC_RELEASE);
        return -e;
    }
    logf_line("T257_BEGIN page_size=%llu pages=%llu base=%p size=0x%llx no_esr=%d dir=%s\n", (unsigned long long)PAGE,
              (unsigned long long)g_pages, (void *)base, (unsigned long long)size, g_no_esr, g_dir);
    return 0;
}

void t257_begin(void) {
    const char *dir = getenv("T257_DIR");
    if (!dir || !*dir) return;
    int rc = t257_begin_range(guest, LIFT_GUEST_SIZE, dir);
    if (rc) logf_line("T257_BEGIN_FAIL rc=%d\n", rc);
}

void t257_snapshot(const char *tag, uint64_t flip) {
    if (!g_st) return;
#ifdef LIFT_LOADING_MEMORY
    extern void lift_loading_memory_snapshot(uint64_t flip);
    lift_loading_memory_snapshot(flip);
#endif
    T257Totals t;
    t257_totals(&t);
    char path[700];
    snprintf(path, sizeof path, "%s/%s.bin", g_dir, tag);
    int fd = open(path, O_WRONLY | O_CREAT | O_TRUNC | O_CLOEXEC, 0644);
    uint64_t written = 0;
    if (fd >= 0) {
        struct { char magic[8]; uint64_t page_size, pages, flip, base, records, faults, esr_seen, esr_missing, inferred, t_ns; } h;
        memset(&h, 0, sizeof h);
        memcpy(h.magic, "T257SNP1", 8);
        h.page_size = PAGE; h.pages = g_pages; h.flip = flip; h.base = (uint64_t)(uintptr_t)g_base;
        h.records = t.touched; h.faults = t.faults; h.esr_seen = t.esr_seen; h.esr_missing = t.esr_missing;
        h.inferred = t.inferred_write_only; h.t_ns = now_ns() - g_t0_ns;
        (void)!write(fd, &h, sizeof h);
        enum { BATCH = 1024 };
        static T257Record buf[BATCH];
        unsigned n = 0;
        for (uint64_t p = 0; p < g_pages; p++) {
            uint8_t s = __atomic_load_n(&g_st[p], __ATOMIC_ACQUIRE);
            if (!(s & (ST_R | ST_W))) continue;
            T257Record *r = &buf[n++];
            memset(r, 0, sizeof *r);
            r->page = (uint32_t)p; r->state = s;
            if (s & ST_R) { r->pc_r = g_first_r[p].pc; r->lr_r = g_first_r[p].lr; r->seq_r = g_first_r[p].seq; r->tid_r = g_first_r[p].tid; r->ctx_r = g_first_r[p].ctx; }
            if (s & ST_W) { r->pc_w = g_first_w[p].pc; r->lr_w = g_first_w[p].lr; r->seq_w = g_first_w[p].seq; r->tid_w = g_first_w[p].tid; r->ctx_w = g_first_w[p].ctx; }
            if (n == BATCH) { (void)!write(fd, buf, sizeof buf); written += n; n = 0; }
        }
        if (n) { (void)!write(fd, buf, n * sizeof *buf); written += n; }
        close(fd);
    }
    logf_line("T257_SNAPSHOT tag=%s flip=%llu t_ms=%llu read=%llu write=%llu touched=%llu io=%llu faults=%llu esr=%llu "
              "esr_missing=%llu inferred_write_only=%llu records=%llu file=%s\n", tag, (unsigned long long)flip,
              (unsigned long long)((now_ns() - g_t0_ns) / 1000000ull), (unsigned long long)t.reads,
              (unsigned long long)t.writes, (unsigned long long)t.touched, (unsigned long long)t.io_pages,
              (unsigned long long)t.faults, (unsigned long long)t.esr_seen, (unsigned long long)t.esr_missing,
              (unsigned long long)t.inferred_write_only, (unsigned long long)written, fd >= 0 ? path : "open_failed");
}

void t257_stop(const char *why) {
    if (!g_st || !__atomic_exchange_n(&g_on, 0, __ATOMIC_ACQ_REL)) return;
    int rc = mprotect(g_base, g_size, PROT_READ | PROT_WRITE);
    logf_line("T257_STOP why=%s mprotect_rw=%d\n", why ? why : "-", rc ? -errno : 0);
}

/* Logo marker: the first flip whose PM4 carries at least T257_SCENE_DRAWS draws (default 50) is the
 * first frame of the "Press Any Button" logo scene (reference run-20261121-menu2: flips 1-1649 have
 * at most 1 draw, flip 1650 has 106 draws / 28 dispatches).  T257_PLUS flips later (default 36,
 * i.e. reference flip 1686, whose capture shows the logo screen) counting stops and that flip is
 * dumped for visual verification. */
static uint64_t g_logo_first, g_logo_target;
static unsigned scene_draws(void) {
    const char *e = getenv("T257_SCENE_DRAWS");
    return e && *e ? (unsigned)strtoul(e, NULL, 10) : 50u;
}
static unsigned plus_flips(void) {
    const char *e = getenv("T257_PLUS");
    return e && *e ? (unsigned)strtoul(e, NULL, 10) : 36u;
}

/* T265 menu stage (T257_STAGE=menu): counting continues past the logo target while the pad script presses
 * OPTIONS.  The menu scene is the first flip after the logo scene with at least T257_MENU_DRAWS draws (default
 * 30) and at most T257_MENU_DISPATCHES dispatches (default 24): reference flips 1650-1754 keep 28 or more
 * dispatches, flip 1755 (39 draws / 21 dispatches) opens the menu and flip 1792 = 1755 + 37 is the archived
 * "Start New Career" capture.  T257_MENU_PLUS flips later (default 37) counting stops and that flip is dumped. */
static uint64_t g_menu_first, g_menu_target;
/* Host-only T267 continuation: stop inputs at the loading signature and follow the new video instance.
 * Generation-qualified lifecycle events prevent the initial prompt movie from satisfying this marker. */
static int career_stage(void) { const char *e = getenv("T267_CAREER"); return e && *e == '1'; }
static uint64_t g_loading_first, g_video_root_gen, g_video_decode_gen;
static unsigned g_video_done;
static uint64_t g_post_first, g_post_target, g_timeout_target, g_video_end_flip;
static unsigned g_post_streak;
void t267_thread_event(int slot, uint64_t fn, uint64_t generation, int done) {
    if (!career_stage() || (fn != 0x5eba90 && fn != 0x60b6d0)) return;
    logf_line("T267_VIDEO_THREAD slot=%d fn=0x%llx generation=%llu done=%d\n", slot,
              (unsigned long long)fn, (unsigned long long)generation, done);
    if (!__atomic_load_n(&g_menu_first, __ATOMIC_ACQUIRE)) return;
    if (!done && fn == 0x5eba90) {
        __atomic_store_n(&g_video_done, 0, __ATOMIC_RELEASE);
        if (__atomic_load_n(&g_video_decode_gen, __ATOMIC_ACQUIRE) < generation)
            __atomic_store_n(&g_video_decode_gen, 0, __ATOMIC_RELEASE);
        __atomic_store_n(&g_video_root_gen, generation, __ATOMIC_RELEASE);
    } else if (!done && fn == 0x60b6d0) {
        uint64_t old = __atomic_load_n(&g_video_decode_gen, __ATOMIC_ACQUIRE);
        while (generation > old && !__atomic_compare_exchange_n(&g_video_decode_gen, &old, generation, 0, __ATOMIC_ACQ_REL, __ATOMIC_ACQUIRE)) {}
    } else if (done) {
        unsigned bit = fn == 0x5eba90 && generation == __atomic_load_n(&g_video_root_gen, __ATOMIC_ACQUIRE) ? 1u :
                       fn == 0x60b6d0 && generation == __atomic_load_n(&g_video_decode_gen, __ATOMIC_ACQUIRE) ? 2u : 0u;
        if (bit) __atomic_fetch_or(&g_video_done, bit, __ATOMIC_ACQ_REL);
    }
}
uint32_t t267_pad_buttons(uint64_t us) {
    static uint64_t start;
    if (!career_stage() || !__atomic_load_n(&g_menu_first, __ATOMIC_ACQUIRE) ||
        __atomic_load_n(&g_loading_first, __ATOMIC_ACQUIRE)) return 0;
    if (!start) start = us;
    uint64_t elapsed = us - start, phase = elapsed % 5000000;
    return elapsed >= 5000000 && phase < 600000 ? 0x4000u : 0;
}
int t267_pad_owns(void) { return career_stage() && __atomic_load_n(&g_menu_first, __ATOMIC_ACQUIRE) != 0; }

static unsigned env_u(const char *name, unsigned dflt) {
    const char *e = getenv(name);
    return e && *e ? (unsigned)strtoul(e, NULL, 10) : dflt;
}
static int menu_stage(void) {
    const char *e = getenv("T257_STAGE");
    return e && !strcmp(e, "menu");
}

int t257_before_flip(uint64_t id) {
    if (!g_st || !t257_active()) return 0;
    if (career_stage() && g_menu_first) {
        uint64_t delta = id - g_menu_first;
        uint64_t loading = __atomic_load_n(&g_loading_first, __ATOMIC_ACQUIRE);
        const int ended = __atomic_load_n(&g_video_done, __ATOMIC_ACQUIRE) == 3;
        if (ended && loading && !g_video_end_flip) {
            g_video_end_flip = id;
            logf_line("T267_VIDEO_ENDED next_flip=%llu root_generation=%llu decode_generation=%llu\n",
                      (unsigned long long)id,(unsigned long long)__atomic_load_n(&g_video_root_gen,__ATOMIC_ACQUIRE),
                      (unsigned long long)__atomic_load_n(&g_video_decode_gen,__ATOMIC_ACQUIRE));
        }
        char stop_path[700]; snprintf(stop_path, sizeof stop_path, "%s/stop-request", g_dir);
        if (!g_timeout_target && access(stop_path, F_OK) == 0) g_timeout_target = id + 2;
        int capture = (delta >= 35 && delta <= 37) || (loading && id > loading && id <= loading + 3) ||
                      (g_video_end_flip && id < g_video_end_flip + 16) || g_post_streak || g_timeout_target;
        if (capture) {
            char tag[64]; snprintf(tag, sizeof tag, "career_%llu", (unsigned long long)id);
            t257_snapshot(tag, id);
        }
#ifdef LIFT_LOADING_MEMORY
        if (loading && id == loading + 3) {
            t257_stop("loading_memory");
            logf_line("T257_DONE loading_memory flip=%llu\n", (unsigned long long)id);
            return 1;
        }
#endif
        if ((g_post_target && id >= g_post_target) || (g_timeout_target && id >= g_timeout_target)) {
            t257_stop(g_post_target ? "post_video" : "career_timeout");
            logf_line("T257_DONE %s flip=%llu first_signature=%llu\n",g_post_target ? "post_video" : "career_timeout",
                      (unsigned long long)id,(unsigned long long)g_post_first);
            return 1;
        }
        if (capture) return 1;
    }
    if (g_logo_target && id == g_logo_target) {
        t257_snapshot("logo_target", id);
        if (menu_stage()) return 0;
        t257_stop("logo_target");
        logf_line("T257_DONE logo_first=%llu logo_target=%llu\n", (unsigned long long)g_logo_first, (unsigned long long)id);
        return 1;
    }
    if (g_menu_target && id == g_menu_target && !career_stage()) {
        t257_snapshot("menu_target", id);
        t257_stop("menu_target");
        logf_line("T257_DONE logo_first=%llu menu_first=%llu menu_target=%llu\n", (unsigned long long)g_logo_first,
                  (unsigned long long)g_menu_first, (unsigned long long)id);
        return 1;
    }
    return 0;
}

void t257_after_flip(uint64_t id, uint32_t draws, uint32_t dispatches) {
    if (!t257_active()) return;
    if (career_stage() && g_menu_first) {
        if (!g_loading_first && draws == 15 && (dispatches == 9 || dispatches == 18)) {
            __atomic_store_n(&g_loading_first, id, __ATOMIC_RELEASE);
            logf_line("T267_LOADING_BEGIN flip=%llu pad_neutral=1 root_generation=%llu decode_generation=%llu\n",
                      (unsigned long long)id,(unsigned long long)__atomic_load_n(&g_video_root_gen,__ATOMIC_ACQUIRE),
                      (unsigned long long)__atomic_load_n(&g_video_decode_gen,__ATOMIC_ACQUIRE));
        }
        if (g_loading_first && __atomic_load_n(&g_video_done, __ATOMIC_ACQUIRE) == 3) {
            if (draws >= 30) {
                if (!g_post_streak) g_post_first = id;
                if (++g_post_streak == 3) {
                    g_post_target = id + 1;
                    logf_line("T267_POST_VIDEO first=%llu confirmed=%llu target=%llu draws=%u dispatches=%u\n",
                              (unsigned long long)g_post_first,(unsigned long long)id,
                              (unsigned long long)g_post_target,draws,dispatches);
                }
            } else { g_post_streak = 0; g_post_first = 0; }
        }
    }
    if (g_logo_first && !g_menu_first && menu_stage() && id > g_logo_first && draws >= env_u("T257_MENU_DRAWS", 30u) &&
        dispatches <= env_u("T257_MENU_DISPATCHES", 24u)) {
        __atomic_store_n(&g_menu_first, id, __ATOMIC_RELEASE);
        g_menu_target = id + env_u("T257_MENU_PLUS", 37u);
        logf_line("T257_MARK menu_first flip=%llu draws=%u dispatches=%u target=%llu\n", (unsigned long long)id, draws,
                  dispatches, (unsigned long long)g_menu_target);
        t257_snapshot("menu_first", id);
    } else if (!g_logo_first && draws >= scene_draws()) {
        g_logo_first = id;
        g_logo_target = id + plus_flips();
        logf_line("T257_MARK logo_first flip=%llu draws=%u dispatches=%u target=%llu\n", (unsigned long long)id, draws,
                  dispatches, (unsigned long long)g_logo_target);
        t257_snapshot("logo_first", id);
    } else if (id % 200u == 0) {
        T257Totals t;
        t257_totals(&t);
        logf_line("T257_COUNT flip=%llu t_ms=%llu read=%llu write=%llu touched=%llu faults=%llu esr_missing=%llu\n",
                  (unsigned long long)id, (unsigned long long)((now_ns() - g_t0_ns) / 1000000ull),
                  (unsigned long long)t.reads, (unsigned long long)t.writes, (unsigned long long)t.touched,
                  (unsigned long long)t.faults, (unsigned long long)t.esr_missing);
    }
}

/* ---- kernel accesses: read()/write() on arena buffers go through user space */
ssize_t __real_read(int fd, void *buf, size_t n);
ssize_t __real_write(int fd, const void *buf, size_t n);
static int in_arena(const void *p) {
    uintptr_t a = (uintptr_t)p, b = (uintptr_t)g_base;
    return g_st && a >= b && a - b < g_size;
}
ssize_t __wrap_read(int fd, void *buf, size_t n) {
    if (!in_arena(buf) || !__atomic_load_n(&g_on, __ATOMIC_ACQUIRE)) return __real_read(fd, buf, n);
    enum { CHUNK = 1u << 20 };
    static __thread uint8_t *bounce;
    if (!bounce) {
        void *p = mmap(NULL, CHUNK, PROT_READ | PROT_WRITE, MAP_PRIVATE | MAP_ANONYMOUS, -1, 0);
        if (p == MAP_FAILED) { errno = ENOMEM; return -1; }
        bounce = p;
    }
    size_t total = 0;
    while (total < n) {
        size_t want = n - total < CHUNK ? n - total : CHUNK;
        ssize_t got = __real_read(fd, bounce, want);
        if (got < 0) return total ? (ssize_t)total : got;
        if (!got) break;
        uint8_t old = tl_ctx;
        tl_ctx = T257_CTX_IO_READ;
        memcpy((uint8_t *)buf + total, bounce, (size_t)got);
        tl_ctx = old;
        total += (size_t)got;
        if ((size_t)got < want) break;
    }
    return (ssize_t)total;
}
ssize_t __wrap_write(int fd, const void *buf, size_t n) {
    if (in_arena(buf) && n && __atomic_load_n(&g_on, __ATOMIC_ACQUIRE)) {
        uint8_t old = tl_ctx;
        tl_ctx = T257_CTX_IO_WRITE;
        uintptr_t first = (uintptr_t)buf & ~(uintptr_t)(PAGE - 1), last = ((uintptr_t)buf + n - 1) & ~(uintptr_t)(PAGE - 1);
        for (uintptr_t p = first; p <= last; p += PAGE) {
            uintptr_t at = p < (uintptr_t)buf ? (uintptr_t)buf : p;
            (void)*(volatile const uint8_t *)at;
        }
        tl_ctx = old;
    }
    return __real_write(fd, buf, n);
}

/* glibc's memset clears with DC ZVA; QEMU 8.2 linux-user faults internally ("QEMU internal SIGSEGV")
 * when DC ZVA meets a protected page instead of delivering SIGSEGV (fixture case "zva").  While the
 * census is on, arena destinations are filled with plain stores (-Wl,--wrap=memset). */
void *__real_memset(void *dst, int c, size_t n);
__attribute__((optimize("no-tree-loop-distribute-patterns")))
void *__wrap_memset(void *dst, int c, size_t n) {
    if (!n || !__atomic_load_n(&g_on, __ATOMIC_ACQUIRE) ||
        (!in_arena(dst) && !in_arena((uint8_t *)dst + n - 1) &&
         !((uintptr_t)dst < (uintptr_t)g_base && (uintptr_t)dst + n > (uintptr_t)g_base)))
        return __real_memset(dst, c, n);
    uint8_t *p = dst, *end = p + n;
    const uint8_t b = (uint8_t)c;
    while (p < end && ((uintptr_t)p & 7u)) *p++ = b;
    const uint64_t w = 0x0101010101010101ull * b;
    for (; p + 8 <= end; p += 8) *(volatile uint64_t *)(void *)p = w;
    while (p < end) *p++ = b;
    return dst;
}
