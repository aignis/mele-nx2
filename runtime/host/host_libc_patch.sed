# The host bench must not spend minutes scanning the whole 3.5 GiB guest arena if
# Switch exposes the physical timer at EL0; use the same monotonic timer on AArch64 host.
s/cntvct_el0/cntpct_el0/g
# a malformed wide format string is not NUL-terminated.  Real UE formats here are
# short; preserve the normal loop while bounding this diagnostic platform path.
s/for (uint64_t i = 0; gok(fmt + i \* (uint64_t)isz, (uint64_t)isz); i++) {/for (uint64_t i = 0; i < 0x10000u \&\& gok(fmt + i * (uint64_t)isz, (uint64_t)isz); i++) {/
/if (out && gok(out, 8)) \*\(uint64_t \*\)\(void \*\)\(guest + out\) = \(uint64_t\)\(idx + 1\);/a\        me1_switch_to(idx);/
# Host-only cooperative equivalent of bare timer preemption for a zero-duration sleep.
s/me1_sleep_ns(rdi \* 1000u);/if (!rdi) me1_yield(); else me1_sleep_ns(rdi * 1000u);/
# Host-only clock polling yield; place the declaration after the source BOM.
2i\extern void me1_time_yield(uint64_t);
s/if (str_eq(name, "sceKernelGetProcessTimeCounter")) uint64_t _me1_t = cnt_value(); me1_time_yield(_me1_t); return _me1_t;/if (str_eq(name, "sceKernelGetProcessTimeCounter")) { uint64_t _me1_t = cnt_value(); me1_time_yield(_me1_t); return _me1_t; }/
s/if (str_eq(name, "sceKernelReadTsc")) uint64_t _me1_t = cnt_value(); me1_time_yield(_me1_t); return _me1_t;/if (str_eq(name, "sceKernelReadTsc")) { uint64_t _me1_t = cnt_value(); me1_time_yield(_me1_t); return _me1_t; }/
/GetProcessTimeCounter.*return cnt_value();/c\    if (str_eq(name, "sceKernelGetProcessTimeCounter")) { uint64_t _me1_t = cnt_value(); me1_time_yield(_me1_t); return _me1_t; }
s/uint64_t c = cnt_value(), f = cnt_freq();/uint64_t c = cnt_value(); me1_time_yield(c); uint64_t f = cnt_freq();/
# Host POSIX can open a directory read-only; PS4 FIOS FHOpenSync rejects it.
/static int fios_open_path(const char \*p) {/a\    if (fios_is_dir(p)) return -1;
/static int64_t fios_size_of(const char \*p) {/a\    if (fl_is_dir(p)) return -1;
# The shipped install contains an empty writable cache directory, which is not
# represented by the file-only host index.  FIOS must still enumerate it.
/static int fl_is_dir(const char \*path) {/a\    extern uint64_t me1_threads_current_guest_fn(void);
/int k = fl_norm(path, key, sizeof key, 1);/a\    if (k == 14 && !memcmp(key, "biogame/cache/", 14)) return 1;
/int name_off = 0x18 + m + h->klen;/c\        int name_off = m + h->klen;
/static void wpf_trace(const char \*fn, uint64_t fmt, uint64_t out) {/a\    extern uint64_t me1_threads_current_guest_fn(void);
/me1_puts("\\\"\\n");/a\    if (wpf_has(out, "Failed to find") || wpf_has(out, "Assertion failed")) { me1_puts("[appErrorf] formatted=" ); wpf_put_w(out); me1_log(" caller_thread_fn=", me1_threads_current_guest_fn()); }
# Platforms whose embedded TOC blob is empty (NRO, bench) must not register it:
# the empty blob shadows the real OrbisTOC.bin and FileGetSize returns 0 (decision #68).
s/^    fios_nfiles = 1;/    fios_nfiles = fios_files[0].size ? 1 : 0;/
# lift_heap.c (when linked) owns the malloc family: report its top, not the idle bump pointer of bare.
s/^uint64_t me1_heap_top(void) { return heap_next; }/uint64_t me1_heap_top(void) { extern uint64_t lift_heap_top(void) __attribute__((weak)); uint64_t _t = lift_heap_top ? lift_heap_top() : 0; return _t ? _t : heap_next; }/
# Runtime game root: retain the existing FIOS path normalization and caller buffer.
s/const char \*root = ME1_HOST_ROOT;/extern const char *host_game_root(const char *); const char *root = host_game_root(ME1_HOST_ROOT);/
/while (\*root \&\& n < cap - 1) buf\[n++\] = \*root++;/a\    if (n && n < cap - 1 && buf[n - 1] != '/') buf[n++] = '/';

# Host-only canonical spelling from the existing FIOS index (T945).
/static const char \*sh_hostpath(/i\
/* Use the same normalized exact lookup as FIOS size/enumeration, but keep the\
 * original filelist spelling for case-sensitive host filesystems. Unknown files\
 * retain the existing host fallback; this never fabricates a successful open. */\
static int fl_norm(const char *, char *, int, int);\
static int fl_prefix(const char *, const char *, int);\
static const char *fl_next_line(const char *);\
extern const char filelist_start[], filelist_end[];\
static const char *host_fios_spelling(const char *path, char *out, int cap) {\
    char key[1024];\
    int k = fl_norm(path, key, sizeof key, 0);\
    if (k <= 0 || k >= cap) return path;\
    for (const char *l = filelist_start; l && l < filelist_end && *l; l = fl_next_line(l)) {\
        if (filelist_end - l > k && fl_prefix(l, key, k) && l[k] == '\t') {\
            for (int i = 0; i < k; i++) out[i] = l[i];\
            out[k] = 0;\
            return out;\
        }\
    }\
    return path;\
}
/static const char \*sh_hostpath(.*{/a\    char canonical[SH_PATH_MAX]; p = host_fios_spelling(p, canonical, sizeof canonical);
