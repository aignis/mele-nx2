#include <stdint.h>
#include <stddef.h>
#include <assert.h>
static void target(void){}
typedef struct {uint64_t guest_addr;void(*fn)(void);} Row;
static const Row recomp_dispatch_rows[]={{UINT64_C(121388),target},{UINT64_C(317758),target},{UINT64_C(635517),target},{UINT64_C(832227),target},{UINT64_C(1149571),target},{UINT64_C(1467496),target},{UINT64_C(1664454),target},{UINT64_C(1981472),target},{UINT64_C(2178838),target},{UINT64_C(2495513),target},{UINT64_C(2813253),target},{UINT64_C(3010035),target},{UINT64_C(3328908),target},{UINT64_C(3645801),target},{UINT64_C(3842815),target},{UINT64_C(4159807),target},{UINT64_C(4357677),target},{UINT64_C(4675336),target},{UINT64_C(4991026),target},{UINT64_C(5187776),target}};
static const size_t recomp_dispatch_count=20;
static const uint32_t recomp_dispatch_index[262144]={[0]=2,[1]=3,[2]=4,[3]=5,[4]=6,[5]=7,[6]=8,[7]=9,[8]=10,[9]=11,[10]=12,[11]=13,[12]=14,[13]=15,[14]=16,[15]=17,[16]=18,[17]=19,[18]=20,[262143]=1};
static void *lookup(uint64_t rip){
    uint64_t hash = ((rip ^ (rip >> 12)) * UINT64_C(0x9e3779b97f4a7c15)) >> 46;
    for (unsigned probe = 0; probe < 16; ++probe) {
        uint32_t slot = recomp_dispatch_index[hash];
        if (!slot) return 0;
        if (recomp_dispatch_rows[slot - 1].guest_addr == rip)
            return (void *)recomp_dispatch_rows[slot - 1].fn;
        hash = (hash + 1) & UINT64_C(262143);
    }
    size_t lo = 0, hi = recomp_dispatch_count;
    while (lo < hi) {
        size_t mid = (lo + hi) / 2;
        if (recomp_dispatch_rows[mid].guest_addr < rip)
            lo = mid + 1;
        else
            hi = mid;
    }
    if (lo < recomp_dispatch_count && recomp_dispatch_rows[lo].guest_addr == rip)
        return (void *)recomp_dispatch_rows[lo].fn;
    return 0;
}

int main(void){for(size_t i=0;i<20;i++)assert(lookup(recomp_dispatch_rows[i].guest_addr)==(void*)target);assert(!lookup(UINT64_MAX));assert(!lookup(0));}
