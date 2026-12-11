/* Host-only observations for guest PCs 0x161ecbd and 0x747dda. */
#define _GNU_SOURCE
#include <inttypes.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#define LIMIT 0xe0000000ull
static unsigned long long entries, iter_count, dhread_count, dhread_cooked;
static int lookup_active;
extern uint8_t *guest;
void tarray_write_dump(void);
void gate_dump(void);
void lift_trace_hle(const char *name, uint64_t site, const uint64_t *a, uint64_t ret) {
    extern void host_thread_probe_hle(const char *, uint64_t, const uint64_t *) __attribute__((weak));
    if (host_thread_probe_hle) host_thread_probe_hle(name,site,a);
    (void)site;
    { extern unsigned init_hle_window;
      if (!strcmp(name, "sceFiosFHOpenSync") && a[3] < LIMIT - 64 && memmem(guest + a[3], 64, "OrbisTOC", 8)) init_hle_window = 60;
      if (init_hle_window) { init_hle_window--; printf("INIT_HLE %s site=0x%" PRIx64 " rdi=0x%" PRIx64 " rsi=0x%" PRIx64 " rdx=0x%" PRIx64 " rcx=0x%" PRIx64 " ret=0x%" PRIx64 "\n", name, site, a[5], a[4], a[3], a[2], ret); fflush(stdout); } }
    if (strcmp(name, "sceFiosDHReadSync") || ret || a[3] >= LIMIT || LIMIT-a[3] < 0x19) return;
    dhread_count++;
    uint64_t p = a[3] + 0x18, n = LIMIT-p;
    if (n > 1024) n=1024;
    const char *path = (const char *)guest+p;
    if (!memchr(path, 0, (size_t)n)) return;
    if (strstr(path, "cookedorbis/") || strstr(path, "CookedOrbis/")) {
        dhread_cooked++;
        if (strstr(path, "Core.xxx")) {
            uint32_t flags; uint64_t size;
            memcpy(&size,guest+a[3],8); memcpy(&flags,guest+a[3]+8,4);
            printf("CORE_PROBE_DHREAD n=%llu cooked=%llu size=%llu flags=0x%x path=%s\n", dhread_count, dhread_cooked, (unsigned long long)size, flags, path);
            fflush(stdout);
        }
    }
}
static uint64_t read64(const uint8_t *g, uint64_t p) {
    uint64_t v=0; if (p < LIMIT && 8 <= LIMIT-p) memcpy(&v,g+p,8); return v;
}
void core_probe_entry(const uint8_t *guest, uint64_t rsi) {
    printf("CORE_PROBE_ENTRY n=%llu rsi=0x%" PRIx64 " name=\"", ++entries, rsi);
    if (rsi >= LIMIT) printf("<OUT_OF_ARENA>");
    else {
        uint64_t max = LIMIT-rsi; if (max>1024) max=1024;
        uint64_t i=0;
        for (; i<max && guest[rsi+i]; i++) {
            unsigned c=guest[rsi+i];
            if (c>=32 && c<127 && c!='\\' && c!='"') putchar(c);
            else printf("\\x%02x", c);
        }
        if (i==max) printf("<TRUNCATED>");
    }
    printf("\"\n"); fflush(stdout);
}
void core_probe_iter(const uint8_t *g, uint64_t entry) {
    if (entry >= LIMIT || LIMIT-entry < 0x19) return;
    uint64_t p=entry+0x18, n=LIMIT-p; if (n>1024) n=1024;
    const char *path=(const char *)g+p;
    if (!memchr(path, 0, (size_t)n)) return;
    uint32_t flags; uint16_t name_off;
    memcpy(&flags,g+entry+8,4); memcpy(&name_off,g+entry+16,2);
    size_t len=strlen(path);
    printf("CORE_PROBE_ITER n=%llu flags=0x%x path=\"%s\" name_off=%u name=\"%s\"\n",
           ++iter_count,flags,path,name_off,name_off<=len ? path+name_off : "<OUT_OF_PATH>");
    uint64_t array=read64(g,0x2777e00); uint32_t count=0;
    memcpy(&count,g+0x2777e08,4);
    printf("CORE_PROBE_LIST n=%llu array=0x%llx count=%u\n",iter_count,(unsigned long long)array,count);
    fflush(stdout);
}
void core_probe_resolver(const uint8_t *guest, uint64_t rsi) {
    extern void host_thread_probe_dump(void) __attribute__((weak));
    static int once;
    if (once) return;
    static const uint16_t core[] = {'C','o','r','e',0};
    if (rsi >= LIMIT || sizeof core > LIMIT-rsi || memcmp(guest+rsi, core, sizeof core)) return;
    once = 1; lookup_active = 1;
    if (host_thread_probe_dump) host_thread_probe_dump();
    uint64_t obj=read64(guest,0x26b4058), vt=read64(guest,obj), fn=read64(guest,vt+0x10);
    printf("CORE_PROBE_RESOLVER obj=0x%" PRIx64 " vtable=0x%" PRIx64 " slot10=0x%" PRIx64 " rsi=0x%" PRIx64 " entries=%llu iter=%llu dhread=%llu cooked=%llu\n",obj,vt,fn,rsi,entries,iter_count,dhread_count,dhread_cooked);
    tarray_write_dump();
    gate_dump();
    fflush(stdout);
}

extern int me1_current_slot(void);

/* Generic function-entry probe: fiber and caller guest PC (top of guest stack). */
void fn_entry_probe(const uint8_t *g, uint64_t rsp, uint64_t site, uint64_t rdi) {
    uint64_t gret = read64(g, rsp);
    printf("FN_ENTRY site=0x%" PRIx64 " slot=%d rdi=0x%" PRIx64 " gret=0x%" PRIx64 "\n",
           site, me1_current_slot(), rdi, gret);
    fflush(stdout);
}

/* Constructor _fn_0x16b0c40: who constructs the package-list object and on which fiber.
 * gret = caller guest PC (top of guest stack at entry). */
void list_probe_ctor(const uint8_t *g, uint64_t rsp, uint64_t site, uint64_t rdi) {
    uint64_t gret = read64(g, rsp);
    printf("LIST_CTOR site=0x%" PRIx64 " slot=%d obj=0x%" PRIx64 " gret=0x%" PRIx64 "\n",
           site, me1_current_slot(), rdi, gret);
    fflush(stdout);
}

/* Queries _fn_0x16b3e70 / _fn_0x16b54e0: fiber, caller and looked-up wide string. */
void list_probe_query(const uint8_t *g, uint64_t rsp, uint64_t site, uint64_t rdi, uint64_t rsi) {
    uint64_t gret = read64(g, rsp);
    printf("LIST_QUERY site=0x%" PRIx64 " slot=%d obj=0x%" PRIx64 " gret=0x%" PRIx64 " rsi=0x%" PRIx64 " wide=\"",
           site, me1_current_slot(), rdi, gret, rsi);
    if (rsi >= LIMIT) printf("<OUT_OF_ARENA>");
    else for (unsigned i = 0; i < 256 && rsi + 2ull*i + 2 <= LIMIT; i++) {
        uint16_t ch; memcpy(&ch, g + rsi + 2ull*i, 2);
        if (!ch) break;
        if (ch >= 32 && ch < 127) putchar((char)ch); else printf("\\u%04x", ch);
    }
    printf("\"\n"); fflush(stdout);
}

static uint32_t read32(const uint8_t *g, uint64_t p) {
    uint32_t v = 0; if (p < LIMIT && 4 <= LIMIT - p) memcpy(&v, g + p, 4); return v;
}

/* Per-entry TArray write at 0x161efd1 in _fn_0x161e3f0: destination array base,
 * data pointer, element index (offset>>4), count and capacity. */
typedef struct { uint64_t base, data, dest; uint32_t index, count, cap; } TArrayRec;
static unsigned tw_count;
static TArrayRec tw_last[5];
void tarray_write_probe(const uint8_t *g, uint64_t rbp, uint64_t tag, uint64_t data, uint64_t offset) {
    uint64_t base = read64(g, rbp - 1192);      /* [RBP-0x4a8] holds the TArray pointer */
    uint64_t data_p = read64(g, base);
    uint32_t count = read32(g, base + 8);
    uint32_t cap = read32(g, base + 12);
    uint32_t index = (uint32_t)(offset >> 4);
    uint64_t dest = data + offset;
    (void)tag;
    if (tw_count < 20)
        printf("TARRAY_WRITE n=%u base=0x%" PRIx64 " data=0x%" PRIx64 " index=%u count=%u cap=%u dest=0x%" PRIx64 " data_p=0x%" PRIx64 "\n",
               tw_count, base, data, index, count, cap, dest, data_p);
    tw_last[tw_count % 5] = (TArrayRec){base, data, dest, index, count, cap};
    tw_count++;
}
void tarray_write_dump(void) {
    if (!tw_count) return;
    printf("TARRAY_WRITE_TOTAL total=%u\n", tw_count);
    unsigned n = tw_count < 5 ? tw_count : 5;
    for (unsigned k = 0; k < n; k++) {
        unsigned i = (tw_count - n + k) % 5;
        printf("TARRAY_WRITE_LAST base=0x%" PRIx64 " data=0x%" PRIx64 " index=%u count=%u cap=%u dest=0x%" PRIx64 "\n",
               tw_last[i].base, tw_last[i].data, tw_last[i].index, tw_last[i].count, tw_last[i].cap, tw_last[i].dest);
    }
    fflush(stdout);
}

/* Gate at 0x161ef58 in _fn_0x161e3f0: does the entry pass the write gate?
 * r13 = return of _fn_0x759760, flag = [RBP-0x4b8] & 1, base = TArray arg2. */
typedef struct { uint32_t r13; uint32_t flag; uint64_t base; } GateRec;
static unsigned gp_count, gp_r13_zero, gp_flag_set, gp_nonzero_printed;
static GateRec gp_last[5];
void gate_probe(const uint8_t *g, uint64_t rbp, uint64_t tag, uint64_t r13, uint64_t rbx) {
    (void)tag; (void)rbx;
    uint32_t r13l = (uint32_t)r13 & 0xff;
    uint32_t flag = (uint32_t)g[rbp - 1208] & 1u;   /* [RBP+0xfffffb48] = R9L */
    uint64_t base = read64(g, rbp - 1192);          /* [RBP+0xfffffb58] = TArray (arg2) */
    if (gp_count < 20)
        printf("GATE_759760 n=%u r13l=0x%x flag=%u base=0x%" PRIx64 "\n", gp_count, r13l, flag, base);
    else if (r13l && gp_nonzero_printed < 60)
        printf("GATE_759760 n=%u r13l=0x%x flag=%u base=0x%" PRIx64 " (nonzero)\n", gp_count, r13l, flag, base);
    if (r13l) gp_nonzero_printed++;
    if (!r13l) gp_r13_zero++;
    if (flag) gp_flag_set++;
    gp_last[gp_count % 5] = (GateRec){r13l, flag, base};
    gp_count++;
}
void gate_dump(void) {
    if (!gp_count) return;
    printf("GATE_759760_TOTAL total=%u r13_zero=%u nonzero=%u flag_set=%u\n",
           gp_count, gp_r13_zero, gp_count - gp_r13_zero, gp_flag_set);
    unsigned n = gp_count < 5 ? gp_count : 5;
    for (unsigned k = 0; k < n; k++) {
        unsigned i = (gp_count - n + k) % 5;
        printf("GATE_759760_LAST r13l=0x%x flag=%u base=0x%" PRIx64 "\n", gp_last[i].r13, gp_last[i].flag, gp_last[i].base);
    }
    fflush(stdout);
}

/* Invocation of the virtual enumerator _fn_0x161e3f0:
 * caller (gret), arg1 (directory), arg2 (TArray), arg4 (RCX), arg5 (R8), R9 and fiber. */
static unsigned vc_count;
void vcall_161e3f0_probe(const uint8_t *g, uint64_t rsp, uint64_t arg1, uint64_t arg2,
                         uint64_t arg4, uint64_t arg5, uint64_t r9) {
    uint64_t gret = read64(g, rsp);
    printf("VCALL_161E3F0 n=%u gret=0x%" PRIx64 " arg1=0x%" PRIx64 " arg2=0x%" PRIx64
           " arg4=0x%" PRIx64 " arg5=0x%" PRIx64 " r9=0x%" PRIx64 " r9l=0x%x slot=%d",
           vc_count, gret, arg1, arg2, arg4, arg5, r9, (unsigned)(r9 & 0xffu), me1_current_slot());
    if (arg1 < LIMIT && arg1 > 0x1000) {
        char s[65]; unsigned i = 0;
        for (; i < 64 && arg1 + i < LIMIT && g[arg1 + i]; i++) s[i] = (char)g[arg1 + i];
        s[i] = 0;
        if (i) printf(" dir=\"%s\"", s);
    }
    printf("\n");
    fflush(stdout);
    vc_count++;
}

/* FIOS scanner virtual call at 0x161ecbd: real destination and fiber. */
void scanner_vcall_probe(const uint8_t *g, uint64_t rsi, uint64_t site, uint64_t rdi) {
    uint64_t vt = read64(g, rdi);
    uint64_t dest = read64(g, vt + 0x20);
    entries++;
    printf("SCANNER_VCALL n=%llu site=0x%" PRIx64 " slot=%d obj=0x%" PRIx64 " vtable=0x%" PRIx64 " dest=0x%" PRIx64 " name=\"",
           entries, site, me1_current_slot(), rdi, vt, dest);
    if (rsi >= LIMIT) printf("<OUT_OF_ARENA>");
    else {
        uint64_t max = LIMIT - rsi; if (max > 1024) max = 1024;
        uint64_t i = 0;
        for (; i < max && g[rsi + i]; i++) {
            unsigned c = g[rsi + i];
            if (c >= 32 && c < 127 && c != '\\' && c != '"') putchar(c);
            else printf("\\x%02x", c);
        }
        if (i == max) printf("<TRUNCATED>");
    }
    printf("\"\n"); fflush(stdout);
}

void core_probe_lookup(const uint8_t *g, uint64_t rsi, uint64_t site, uint64_t object) {
    if (!lookup_active) return;
    uint64_t vt=read64(g,object), fn=read64(g,vt+0xd8), array=read64(g,object+0x200);
    uint32_t count=0; if (object < LIMIT && LIMIT-object >= 0x20c) memcpy(&count,g+object+0x208,4);
    printf("CORE_PROBE_LOOKUP site=0x%" PRIx64 " rdi=0x%" PRIx64 " vtable=0x%" PRIx64 " slotd8=0x%" PRIx64 " array=0x%" PRIx64 " count=%u rsi=0x%" PRIx64 " wide=\"", site, object, vt, fn, array, count, rsi);
    if (rsi>=LIMIT) printf("<OUT_OF_ARENA>");
    else {
        for (unsigned i=0; i<512 && rsi+2ull*i+2<=LIMIT; i++) {
            uint16_t ch; memcpy(&ch,g+rsi+2ull*i,2); if (!ch) break;
            if (ch>=32 && ch<127 && ch!='\\' && ch!='"') putchar(ch);
            else printf("\\u%04x", ch);
        }
    }
    printf("\"\n"); fflush(stdout);
}

/* FFileManager::Init path: the slot-0 vcall in _fn_0x7610a0 and the entry of _fn_0x16b3c40.
 * gret = caller guest PC; rax = vtable pointer used by CALL [RAX]; early-out gates of the
 * init: [this+8] (non-zero skips the scan) and bit 0 of byte 0x269de64. */
void init_vcall_probe(const uint8_t *g, uint64_t rsp, uint64_t site, uint64_t rax, uint64_t rdi) {
    printf("INIT_VCALL site=0x%" PRIx64 " slot=%d rdi=0x%" PRIx64 " rax=0x%" PRIx64 " dest=0x%" PRIx64
           " gret=0x%" PRIx64 "\n", site, me1_current_slot(), rdi, rax, read64(g, rax), read64(g, rsp));
    fflush(stdout);
}
unsigned init_hle_window;
void init_entry_probe(const uint8_t *g, uint64_t rsp, uint64_t site, uint64_t rdi) {
    init_hle_window = 0;
    uint32_t this8 = 0; if (rdi < LIMIT && LIMIT - rdi >= 12) memcpy(&this8, g + rdi + 8, 4);
    printf("INIT_ENTRY site=0x%" PRIx64 " slot=%d rdi=0x%" PRIx64 " gret=0x%" PRIx64 " this8=0x%x g269de64=0x%x"
           " count208=%u\n", site, me1_current_slot(), rdi, read64(g, rsp), this8, g[0x269de64],
           (unsigned)read64(g, rdi + 0x208));
    fflush(stdout);
}

/* WAIT_PROBE: _fn_0x163fdb0 (timed event wait: rdi=event object, esi=timeout) and _fn_0x1637540
 * (completion wait over u64 words at obj+0x10..). Rate limited: first calls and every 2000th. */
static void dump_stack(const uint8_t *g, uint64_t rsp, int n) {
    printf(" stack:");
    for (int i = 0; i < n; i++) printf(" %" PRIx64, read64(g, rsp + 8ull * i));
}
void wait_probe_163fdb0(const uint8_t *g, uint64_t rsp, uint64_t site, uint64_t rdi, uint64_t rsi) {
    static unsigned n_main, n_other;
    int slot = me1_current_slot();
    unsigned *c = slot < 0 ? &n_main : &n_other;
    unsigned k = ++*c;
    static uint64_t last_obj[2], last_esi[2]; static unsigned printed[2];
    int mi = slot < 0;
    if (last_obj[mi] == rdi && last_esi[mi] == (rsi & 0xffffffffull)) return;   /* same wait repeated */
    last_obj[mi] = rdi; last_esi[mi] = rsi & 0xffffffffull;
    if (++printed[mi] > (mi ? 3000u : 300u)) return;
    printf("WAIT_EVT n=%u slot=%d obj=0x%" PRIx64 " esi=0x%" PRIx64 " vt=0x%" PRIx64 " w0=0x%" PRIx64 " w8=0x%" PRIx64 " w10=0x%" PRIx64,
           k, slot, rdi, rsi & 0xffffffffull, read64(g, rdi), read64(g, rdi + 8), read64(g, rdi + 16), read64(g, rdi + 24));
    dump_stack(g, rsp, 8);
    printf(" g2614164=%x g26865c8=%x g2778008=%x", (unsigned)read64(g, 0x2614164) & 0xffffffffu,
           (unsigned)read64(g, 0x26865c8) & 0xffffffffu, (unsigned)read64(g, 0x2778008) & 0xffffffffu);
    printf("\n"); fflush(stdout);
}
void wait_probe_1637540(const uint8_t *g, uint64_t rsp, uint64_t site, uint64_t rdi, uint64_t rsi) {
    static unsigned n;
    unsigned k = ++n;
    static uint64_t last_obj; static unsigned printed;
    if (last_obj == rdi) return;
    last_obj = rdi;
    if (++printed > 3000) return;
    printf("WAIT_TASK n=%u slot=%d obj=0x%" PRIx64 " out=0x%" PRIx64 " f138=0x%" PRIx64 " f140=0x%" PRIx64 " words:",
           k, me1_current_slot(), rdi, rsi, read64(g, rdi + 0x138), read64(g, rdi + 0x140));
    for (int i = 0; i < 8; i++) printf(" %" PRIx64, read64(g, rdi + 0x10 + 8ull * i));
    dump_stack(g, rsp, 8);
    printf("\n"); fflush(stdout);
}

/* Render-command ring probes: push at 0x162fad8 (r15 = new command) and Execute 0x165bc10 (rdi = command). */
static unsigned cmd_push_n, cmd_exec_n;
void cmd_push_probe(const uint8_t *g, uint64_t r15, uint64_t site, uint64_t rdi) {
    unsigned k = ++cmd_push_n;
    if (k > 40 && (k % 500)) return;
    printf("CMD_PUSH n=%u slot=%d cmd=0x%" PRIx64 " vt=0x%" PRIx64 " ev=0x%" PRIx64 " g7a8=0x%" PRIx64 " g7b0=0x%" PRIx64 " g7b8=0x%" PRIx64 "\n",
           k, me1_current_slot(), r15, read64(g, r15), read64(g, r15 + 8), read64(g, 0x27477a8), read64(g, 0x27477b0), read64(g, 0x27477b8));
    fflush(stdout);
}
void cmd_exec_probe(const uint8_t *g, uint64_t rsp, uint64_t site, uint64_t rdi) {
    unsigned k = ++cmd_exec_n;
    if (k > 30000) return;
    printf("CMD_EXEC n=%u slot=%d cmd=0x%" PRIx64 " ev=0x%" PRIx64 " gret=0x%" PRIx64 " g7a8=0x%" PRIx64 "\n",
           k, me1_current_slot(), rdi, read64(g, rdi + 8), read64(g, rsp), read64(g, 0x27477a8));
    fflush(stdout);
}

/* Chain walk at 0x1aede7f in _fn_0x1aedc20: rdx = [rbx+0x58]; while (rdx != rax && (rdx = [rdx+0x68])) ; */
void chain_probe(const uint8_t *g, uint64_t rbx, uint64_t site, uint64_t rdi) {
    static unsigned n, printed;
    uint64_t rax = read64(g, 0x277c228);
    uint64_t p = read64(g, rbx + 0x58), nodes[16]; int k = 0, found = 0, cyc = 0;
    for (int i = 0; i < 4096 && p; i++) {
        if (p == rax) { found = 1; break; }
        if (i < 16) nodes[k++] = p;
        p = read64(g, p + 0x68);
        if (i == 4095) cyc = 1;
    }
    n++;
    if (!cyc && printed > 40) return;
    printed++;
    printf("CHAIN n=%u slot=%d rbx=0x%" PRIx64 " rax=0x%" PRIx64 " found=%d cyc=%d nodes:", n, me1_current_slot(), rbx, rax, found, cyc);
    for (int i = 0; i < k && i < 10; i++) printf(" %" PRIx64, nodes[i]);
    printf("\n"); fflush(stdout);
}

/* Producer ring-buffer wait in _fn_0x6a2870 (0x6a29b8): the guest spins on the consumer position with direct
 * branches only (no dispatch, no HLE when the wake event [R15+0x70] is NULL), so the cooperative scheduler never
 * ran the consumer (render thread). Yield once per iteration. */
void spin_yield_probe(const uint8_t *g, uint64_t rsp, uint64_t site, uint64_t rdi) {
    extern void me1_yield(void);
    static unsigned n;
    if (++n <= 5 || (n % 100000) == 0) { printf("SPIN_YIELD n=%u slot=%d\n", n, me1_current_slot()); fflush(stdout); }
    me1_yield();
}
