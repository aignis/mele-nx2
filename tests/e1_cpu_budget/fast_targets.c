/* Host routing fixture only: not validation of the ARM fast libc bodies. */
#include <stdint.h>
#include <string.h>
uint64_t lift_fast_memcpy(uint8_t *g,uint64_t d,uint64_t s,uint64_t n){memmove(g+d,g+s,n);return d;}
#define STUB(fn) uint64_t fn(uint8_t *g,uint64_t a,uint64_t b,uint64_t c){(void)g;(void)b;(void)c;return a;}
STUB(lift_fast_memmove) STUB(lift_fast_memset) STUB(lift_fast_wcscmp)
STUB(lift_fast_threadid) STUB(lift_fast_timecounter) STUB(lift_fast_memcmp)
STUB(lift_fast_strlen) STUB(lift_fast_wcslen)
