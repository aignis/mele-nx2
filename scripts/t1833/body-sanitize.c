#include <stdint.h>
#include <assert.h>
#include <stdio.h>
#include <string.h>
#include <sys/mman.h>
#define GUEST_SIZE 0xe0000000ull
#define FAST_GUEST_SIZE GUEST_SIZE
#define TIER2_COUNT(i) ((void)0)
unsigned hle_guard_hits;
uint8_t *guest;
#define gmem(off) (guest+(off))
static int gok(uint64_t off, uint64_t len) {
    if (off >= GUEST_SIZE || len > GUEST_SIZE - off) {
        __atomic_fetch_add(&hle_guard_hits,1,__ATOMIC_RELAXED);
        return 0;
    }
    return 1;
}
static int fast_gok(uint64_t off, uint64_t len) {
    if (off >= FAST_GUEST_SIZE || len > FAST_GUEST_SIZE - off) {
        __atomic_fetch_add(&hle_guard_hits, 1, __ATOMIC_RELAXED);
        return 0;
    }
    return 1;
}
uint64_t lift_fast_strlen(uint8_t *g,uint64_t a,uint64_t b,uint64_t c) {
    (void)b;(void)c; if (!fast_gok(a,1)) { TIER2_COUNT(5); return 0; }
    uint64_t limit=FAST_GUEST_SIZE-a; if (limit>0x100000) limit=0x100000;
    for (uint64_t i=0;i<limit;i++) if (!g[a+i]) { TIER2_COUNT(5); return i; }
    if (limit<0x100000) return UINT64_MAX;
    TIER2_COUNT(5); return limit;
}
static uint64_t slow(uint64_t rdi,uint64_t rsi,uint64_t rdx){
        if (!gok(rdi, 1)) return 0;
        const uint8_t *p = gmem(rdi);
        uint64_t n = 0;
        while (n < 0x100000 && p[n]) n++;
        return n;
    }

static unsigned count;
static void pair(uint64_t a,uint64_t expected){uint8_t before[4096];memcpy(before,guest,4096);unsigned h=hle_guard_hits;assert(slow(a,123,UINT64_MAX)==expected);unsigned delta=hle_guard_hits-h;h=hle_guard_hits;assert(lift_fast_strlen(guest,a,123,UINT64_MAX)==expected);assert(hle_guard_hits-h==delta && !memcmp(before,guest,4096));count++;}
int main(void){guest=mmap(0,0xe0001000ull,PROT_NONE,MAP_PRIVATE|MAP_ANONYMOUS|MAP_NORESERVE,-1,0);assert(guest!=MAP_FAILED);assert(!mprotect(guest,0x102000,PROT_READ|PROT_WRITE));assert(!mprotect(guest+0xdff00000ull,0x100000,PROT_READ|PROT_WRITE));
for(unsigned a=0;a<16;a++)for(unsigned n=0;n<128;n++){memset(guest+a,0x80,129);guest[a+n]=0;pair(a,n);}guest[0xdfffffff]=0;pair(0xdfffffff,0);pair(UINT64_MAX,0);pair(0xe0000000,0);
memset(guest+4096,0xff,0x100000);guest[4096+0xfffff]=0;pair(4096,0xfffff);guest[4096+0xfffff]=1;pair(4096,0x100000);memset(guest+0xdff00000,0xff,0x100000);pair(0xdff00000,0x100000);assert(lift_fast_strlen(guest,0xdfffffff,0,0)==UINT64_MAX);puts("STRLEN_ASAN_UBSAN_PASS paired_results_guard_memory_boundaries_cap_sentinel");return 0;}
