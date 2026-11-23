/* Unused HLE dependencies are explicit failures, never silent success. */
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
unsigned me1_trace_budget;
const uint8_t toc_blob_start[1] = {0};
extern const uint8_t toc_blob_end[1] __attribute__((alias("toc_blob_start")));
const char filelist_start[1] = {0};
extern const char filelist_end[1] __attribute__((alias("filelist_start")));
void me1_log(const char *s, uint64_t v) { printf("%s%llx\n", s, (unsigned long long)v); }
void me1_puts(const char *s) { fputs(s, stdout); }
void me1_memcpy_note(uint64_t n) { (void)n; }
static void unsupported(const char *name) { fprintf(stderr, "MINI_UNSUPPORTED %s\n", name); exit(95); }
int64_t mini_sh_call(uint64_t op, uint64_t *block) {
    (void)block;
    if (op == 0x15) return -1; /* no command-line debug switches, as in the NRO platform */
    unsupported("semihosting"); return -1;
}
int me1_gnm_dispatch(const char *n, const uint64_t *a, uint64_t *r) { (void)n; (void)a; (void)r; unsupported("gnm"); return 0; }
int me1_math_dispatch(const char *n, const uint64_t *a, uint64_t *r, uint64_t size) {
    (void)a; (void)r; (void)size;
    if (strncmp(n, "scePthread", 10) == 0) return 0; /* not a math import */
    unsupported("math"); return 0;
}
void me1_heapwatch_memcpy(uint64_t dst, uint64_t len, uint64_t site) { (void)dst; (void)len; (void)site; unsupported("heapwatch"); }
int me1_io_hle(const char *n,const uint64_t *a,uint8_t *g,uint64_t s,uint64_t *r) { (void)a;(void)g;(void)s;(void)r; unsupported(n); return 0; }
