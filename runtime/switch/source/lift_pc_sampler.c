/* SPDX-License-Identifier: GPL-2.0-or-later */

#include "lift_pc_sampler.h"
#include "lift_session.h"

#ifdef __SWITCH__
#include <switch.h>
#endif
#include <errno.h>
#include <fcntl.h>
#include <string.h>
#include <unistd.h>

extern void lift_threads_get_os_handles(uint32_t *main_handle, uint32_t *slot21_handle) __attribute__((weak));
extern size_t lift_threads_snapshot_os_handles(uint32_t *main_handle, uint32_t *slot_handles, size_t cap) __attribute__((weak));

static uint32_t g_wd_dump_busy;

static int lift_pc_write_all(int fd, const void *buf, size_t len) {
    const uint8_t *p = (const uint8_t *)buf;
    while (len > 0u) {
        ssize_t n = write(fd, p, len);
        if (n < 0) {
            if (errno == EINTR) continue;
            return -1;
        }
        if (n == 0) return -1;
        p += (size_t)n;
        len -= (size_t)n;
    }
    return 0;
}

typedef struct {
    char data[1024];
    size_t len;
    int fd;
} LiftWdBuf;

static void wd_flush(LiftWdBuf *b) {
    if (b->fd >= 0 && b->len > 0u) {
        (void)lift_pc_write_all(b->fd, b->data, b->len);
    }
    b->len = 0u;
}

static void wd_putc(LiftWdBuf *b, char c) {
    if (b->len >= sizeof(b->data)) wd_flush(b);
    b->data[b->len++] = c;
}

static void wd_puts(LiftWdBuf *b, const char *s) {
    if (!s) s = "unknown";
    while (*s) wd_putc(b, *s++);
}

static void wd_put_u64_dec(LiftWdBuf *b, uint64_t v) {
    char tmp[24];
    size_t n = 0u;
    do {
        tmp[n++] = (char)('0' + (v % 10u));
        v /= 10u;
    } while (v != 0u);
    while (n > 0u) wd_putc(b, tmp[--n]);
}

static void wd_put_i32_dec(LiftWdBuf *b, int32_t v) {
    if (v < 0) {
        wd_putc(b, '-');
        wd_put_u64_dec(b, (uint64_t)(-(int64_t)v));
    } else {
        wd_put_u64_dec(b, (uint64_t)v);
    }
}

static void wd_put_hex(LiftWdBuf *b, uint64_t v) {
    static const char hex[] = "0123456789abcdef";
    char tmp[18];
    size_t n = 0u;
    wd_puts(b, "0x");
    do {
        tmp[n++] = hex[v & 0xfu];
        v >>= 4;
    } while (v != 0u);
    while (n > 0u) wd_putc(b, tmp[--n]);
}

static int wd_open_log(void) {
    char path[512];
    if (lift_session_path(path, sizeof path, "watchdog-threads.log")) {
        int fd = open(path, O_WRONLY | O_CREAT | O_APPEND, 0644);
        if (fd >= 0) return fd;
    }
    return open("/me1/watchdog-threads.log", O_WRONLY | O_CREAT | O_APPEND, 0644);
}

#ifdef __SWITCH__
static void lift_pc_dump_one_thread(LiftWdBuf *b, int32_t slot, uint32_t h,
                                    uint32_t self_h, int have_self_tid, uint64_t self_tid) {
    if (!h) return;
    u64 tid = 0u;
    Result rc_tid = svcGetThreadId(&tid, (Handle)h);
    int is_self = ((self_h != 0u && h == self_h) ||
                   (have_self_tid && R_SUCCEEDED(rc_tid) && tid == self_tid));

    wd_puts(b, "thread slot=");
    wd_put_i32_dec(b, slot);
    wd_puts(b, " handle=");
    wd_put_hex(b, (uint64_t)h);
    wd_puts(b, " tid=");
    if (R_SUCCEEDED(rc_tid)) {
        wd_put_u64_dec(b, (uint64_t)tid);
    } else {
        wd_puts(b, "err_");
        wd_put_hex(b, (uint64_t)(uint32_t)rc_tid);
    }

    if (is_self) {
        wd_puts(b, " self=1\n");
        return;
    }

    Result rc_pause = svcSetThreadActivity((Handle)h, ThreadActivity_Paused);
    if (R_FAILED(rc_pause)) {
        wd_puts(b, " paused=0 rc_pause=");
        wd_put_hex(b, (uint64_t)(uint32_t)rc_pause);
        wd_putc(b, '\n');
        return;
    }

    ThreadContext ctx;
    memset(&ctx, 0, sizeof(ctx));
    Result rc_ctx = svcGetThreadContext3(&ctx, (Handle)h);
    (void)svcSetThreadActivity((Handle)h, ThreadActivity_Runnable);

    if (R_SUCCEEDED(rc_ctx)) {
        wd_puts(b, " pc=");
        wd_put_hex(b, ctx.pc.x);
        wd_puts(b, " lr=");
        wd_put_hex(b, ctx.lr);
        wd_puts(b, " sp=");
        wd_put_hex(b, ctx.sp);
        wd_puts(b, " psr=");
        wd_put_hex(b, (uint64_t)ctx.psr);
        wd_putc(b, '\n');
    } else {
        wd_puts(b, " rc_ctx=");
        wd_put_hex(b, (uint64_t)(uint32_t)rc_ctx);
        wd_putc(b, '\n');
    }
}
#endif /* __SWITCH__ */

/* Lock-free, malloc-free PC+LR dump for all tracked guest threads into watchdog-threads.log. */
void lift_pc_sampler_dump_all_threads(const char *reason) {
    if (__atomic_exchange_n(&g_wd_dump_busy, 1u, __ATOMIC_ACQ_REL)) return;

    int fd = wd_open_log();
    if (fd >= 0) {
        LiftWdBuf b;
        b.len = 0u;
        b.fd = fd;

        wd_puts(&b, "WATCHDOG_DUMP reason=");
        wd_puts(&b, reason ? reason : "unknown");
        wd_puts(&b, " anchor=");
        wd_put_hex(&b, (uint64_t)(uintptr_t)&lift_session_start);

#ifdef __SWITCH__
        Thread *self_t = threadGetSelf();
        uint32_t self_h = self_t ? (uint32_t)self_t->handle : 0u;
        u64 self_tid = 0u;
        int have_self_tid = R_SUCCEEDED(svcGetThreadId(&self_tid, CUR_THREAD_HANDLE)) ? 1 : 0;
        uint64_t tick_ns = armTicksToNs(armGetSystemTick());

        wd_puts(&b, " self_handle=");
        wd_put_hex(&b, (uint64_t)self_h);
        wd_puts(&b, " self_tid=");
        if (have_self_tid) wd_put_u64_dec(&b, (uint64_t)self_tid);
        else wd_putc(&b, '?');
        wd_puts(&b, " tick_ns=");
        wd_put_u64_dec(&b, tick_ns);
        wd_putc(&b, '\n');

        uint32_t main_h = 0u;
        uint32_t slot_handles[64];
        memset(slot_handles, 0, sizeof(slot_handles));
        size_t n_slots = 0u;
        if (lift_threads_snapshot_os_handles) {
            n_slots = lift_threads_snapshot_os_handles(&main_h, slot_handles, 64u);
        } else if (lift_threads_get_os_handles) {
            lift_threads_get_os_handles(&main_h, &slot_handles[21]);
            n_slots = 22u;
        }
        if (n_slots > 64u) n_slots = 64u;

        lift_pc_dump_one_thread(&b, -1, main_h, self_h, have_self_tid, (uint64_t)self_tid);
        for (size_t i = 0u; i < n_slots; i++) {
            lift_pc_dump_one_thread(&b, (int32_t)i, slot_handles[i], self_h, have_self_tid, (uint64_t)self_tid);
        }
#else
        wd_puts(&b, " host=1\n");
#endif
        wd_flush(&b);
        (void)fsync(fd);
        (void)close(fd);
    }

    __atomic_store_n(&g_wd_dump_busy, 0u, __ATOMIC_RELEASE);
}

#if defined(LIFT_PC_SAMPLER) && LIFT_PC_SAMPLER

#include "lift_2c0.h"
#include <stdio.h>

enum {
    LIFT_PC_SAMPLE_CAP = 32768u,
    LIFT_PC_PERIOD_NS = 4000000ll, /* 250 Hz */
    LIFT_PC_MAX_CONSEC_FAILS = 3u
};

static LiftPcSampleRecord g_pc_samples[LIFT_PC_SAMPLE_CAP];
static uint32_t g_pc_sample_count;
static uint32_t g_pc_started;
static uint32_t g_pc_stopped;
static uint32_t g_pc_stop_req;
static uint32_t g_pc_auto_off;
static uint32_t g_pc_thread_created;
static uint64_t g_pc_start_ns;
#ifdef __SWITCH__
static Thread g_pc_thread;
#endif

#ifdef __SWITCH__
/* Sample one target thread OS handle safely using Pause -> GetContext3 -> Runnable. */
static int lift_pc_sample_one(uint32_t h, int32_t slot, uint64_t now_ns) {
    Result rc = svcSetThreadActivity((Handle)h, ThreadActivity_Paused);
    if (R_FAILED(rc)) return -1;

    ThreadContext ctx;
    memset(&ctx, 0, sizeof(ctx));
    rc = svcGetThreadContext3(&ctx, (Handle)h);
    (void)svcSetThreadActivity((Handle)h, ThreadActivity_Runnable);
    if (R_FAILED(rc)) return -1;

    uint32_t idx = g_pc_sample_count;
    if (idx < LIFT_PC_SAMPLE_CAP) {
        g_pc_samples[idx].ts_ns = (now_ns >= g_pc_start_ns) ? (now_ns - g_pc_start_ns) : 0u;
        g_pc_samples[idx].pc = ctx.pc.x;
        g_pc_samples[idx].slot = slot;
        g_pc_samples[idx].flags = ctx.psr;
        g_pc_sample_count = idx + 1u;
    }
    return 0;
}

static void lift_pc_sampler_thread_fn(void *arg) {
    (void)arg;
#ifdef LIFT_T73_SIX_CORE
    lift_2c0_bind_role(LIFT_2C0_AUX);
#else
    (void)svcSetThreadCoreMask(CUR_THREAD_HANDLE, 5, 1ULL << 5);
#endif
    static const int32_t slots[2] = {-1, 21};
    uint32_t slot_fails[2] = {0u, 0u};
    uint8_t slot_disabled[2] = {0u, 0u};
    uint32_t consec_fails = 0u;

    while (!__atomic_load_n(&g_pc_stop_req, __ATOMIC_ACQUIRE) &&
           g_pc_sample_count < LIFT_PC_SAMPLE_CAP) {
        uint32_t handles[2] = {0u, 0u};
        if (lift_threads_get_os_handles) {
            lift_threads_get_os_handles(&handles[0], &handles[1]);
        }
        uint64_t now_ns = armTicksToNs(armGetSystemTick());
        int tick_ok = 0;
        int tick_fail = 0;

        for (unsigned i = 0; i < 2u; i++) {
            if (slot_disabled[i] || !handles[i]) continue;
            if (g_pc_sample_count >= LIFT_PC_SAMPLE_CAP) break;
            if (lift_pc_sample_one(handles[i], slots[i], now_ns) == 0) {
                slot_fails[i] = 0u;
                tick_ok = 1;
            } else {
                slot_fails[i]++;
                tick_fail = 1;
                if (slot_fails[i] >= LIFT_PC_MAX_CONSEC_FAILS) {
                    slot_disabled[i] = 1u;
                }
            }
        }

        if (tick_ok) {
            consec_fails = 0u;
        } else if (tick_fail) {
            consec_fails++;
            if (consec_fails >= LIFT_PC_MAX_CONSEC_FAILS ||
                (slot_disabled[0] && slot_disabled[1])) {
                __atomic_store_n(&g_pc_auto_off, 1u, __ATOMIC_RELEASE);
                break;
            }
        }

        svcSleepThread(LIFT_PC_PERIOD_NS);
    }
}
#endif /* __SWITCH__ */

/* Start core-5 PC sampler thread once tramo=1 begins (idempotent). */
void lift_pc_sampler_start(void) {
    if (__atomic_exchange_n(&g_pc_started, 1u, __ATOMIC_ACQ_REL)) return;
    __atomic_store_n(&g_pc_stop_req, 0u, __ATOMIC_RELEASE);
    __atomic_store_n(&g_pc_auto_off, 0u, __ATOMIC_RELEASE);
    g_pc_sample_count = 0u;
#ifdef __SWITCH__
    g_pc_start_ns = armTicksToNs(armGetSystemTick());
    Result rc = threadCreate(&g_pc_thread, lift_pc_sampler_thread_fn, NULL, NULL,
                             0x10000, 0x30, 5);
    if (R_FAILED(rc)) {
        rc = threadCreate(&g_pc_thread, lift_pc_sampler_thread_fn, NULL, NULL,
                          0x10000, 0x30, -2);
    }
    if (R_SUCCEEDED(rc) && R_SUCCEEDED(threadStart(&g_pc_thread))) {
        __atomic_store_n(&g_pc_thread_created, 1u, __ATOMIC_RELEASE);
    } else {
        if (R_SUCCEEDED(rc)) (void)threadClose(&g_pc_thread);
        __atomic_store_n(&g_pc_auto_off, 1u, __ATOMIC_RELEASE);
    }
#endif
}

/* Stop PC sampler thread before guest handles teardown and dump pc-samples.bin. */
void lift_pc_sampler_stop(void) {
    if (__atomic_exchange_n(&g_pc_stopped, 1u, __ATOMIC_ACQ_REL)) return;
    if (!__atomic_load_n(&g_pc_started, __ATOMIC_ACQUIRE)) return;

    __atomic_store_n(&g_pc_stop_req, 1u, __ATOMIC_RELEASE);
#ifdef __SWITCH__
    if (__atomic_load_n(&g_pc_thread_created, __ATOMIC_ACQUIRE)) {
        (void)threadWaitForExit(&g_pc_thread);
        (void)threadClose(&g_pc_thread);
        __atomic_store_n(&g_pc_thread_created, 0u, __ATOMIC_RELEASE);
    }
#endif

    uint32_t count = g_pc_sample_count;
    if (count > LIFT_PC_SAMPLE_CAP) count = LIFT_PC_SAMPLE_CAP;
    uint32_t auto_off = __atomic_load_n(&g_pc_auto_off, __ATOMIC_ACQUIRE);

    LiftPcSampleHeader hdr;
    hdr.magic[0] = 'M';
    hdr.magic[1] = 'E';
    hdr.magic[2] = '1';
    hdr.magic[3] = 'P';
    hdr.version = 1u;
    hdr.record_size = (uint32_t)sizeof(LiftPcSampleRecord);
    hdr.flags = auto_off ? 1u : 0u;
    hdr.anchor_addr = (uint64_t)(uintptr_t)&lift_session_start;
    hdr.sample_count = (uint64_t)count;

    int write_ok = 0;
    char path[512];
    if (lift_session_path(path, sizeof path, "pc-samples.bin")) {
        int fd = open(path, O_WRONLY | O_CREAT | O_TRUNC, 0644);
        if (fd >= 0) {
            int ok = (lift_pc_write_all(fd, &hdr, sizeof(hdr)) == 0);
            if (ok && count > 0u) {
                ok = (lift_pc_write_all(fd, g_pc_samples,
                                        (size_t)count * sizeof(LiftPcSampleRecord)) == 0);
            }
            if (ok && fsync(fd) != 0) ok = 0;
            if (close(fd) != 0) ok = 0;
            write_ok = ok;
        }
    }

    char line[192];
    snprintf(line, sizeof(line),
             "PC_SAMPLER samples=%u auto_off=%u anchor=0x%llx ok=%d",
             (unsigned)count, (unsigned)auto_off,
             (unsigned long long)hdr.anchor_addr, write_ok);
    lift_session_log_line(line);
}

#endif /* defined(LIFT_PC_SAMPLER) && LIFT_PC_SAMPLER */
