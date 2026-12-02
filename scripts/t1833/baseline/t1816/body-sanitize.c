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
uint64_t lift_fast_memcmp(uint8_t *g,uint64_t a,uint64_t b,uint64_t n) {
    TIER2_COUNT(4);
    if (!fast_gok(a,n) || !fast_gok(b,n)) return 0;
    for (uint64_t i=0;i<n;i++) if (g[a+i]!=g[b+i]) return (uint64_t)((int)g[a+i]-(int)g[b+i]);
    return 0;
}
static uint64_t slow(uint64_t rdi,uint64_t rsi,uint64_t rdx){
        if (!gok(rdi, rdx) || !gok(rsi, rdx)) return 0;
        const uint8_t *x = gmem(rdi), *y = gmem(rsi);
        for (uint64_t i = 0; i < rdx; i++)
            if (x[i] != y[i]) return (uint64_t)((int)x[i] - (int)y[i]);
        return 0;
    }

static unsigned tests;
static void pair(uint64_t a,uint64_t b,uint64_t n){uint8_t before[4096];memcpy(before,guest,4096);unsigned h=hle_guard_hits;uint64_t s=slow(a,b,n);unsigned delta=hle_guard_hits-h;h=hle_guard_hits;uint64_t f=lift_fast_memcmp(guest,a,b,n);assert(f==s && hle_guard_hits-h==delta && !memcmp(before,guest,4096));tests++;}
int main(void){guest=mmap(0,0xe0001000ull,PROT_NONE,MAP_PRIVATE|MAP_ANONYMOUS|MAP_NORESERVE,-1,0);assert(guest!=MAP_FAILED);assert(!mprotect(guest,4096,PROT_READ|PROT_WRITE));assert(!mprotect(guest+0xdffff000ull,4096,PROT_READ|PROT_WRITE));
for(unsigned a=0;a<256;a++)for(unsigned b=0;b<256;b++){guest[64]=a;guest[80]=b;pair(64,80,1);}
for(unsigned n=0;n<65;n++)for(unsigned k=0;k<=n;k++){memset(guest+512,0x77,80);memset(guest+768,0x77,80);if(k<n)guest[768+k]=0x78;pair(513,769,n);pair(512,512,n);pair(512,513,n);}
pair(4095,4095,1);pair(0xdfffffff,0xdfffffff,1);pair(UINT64_MAX,0,0);pair(0,UINT64_MAX,0);pair(0xe0000000,0,0);pair(0xdfffffff,0,2);pair(0,0,UINT64_MAX);pair(0,0xe0000000,0);
assert(!munmap(guest,0xe0001000ull));printf("BODY_ASAN_UBSAN_PASS pairs=%u exact_results_guards_memory_bounds\n",tests);return 0;}
