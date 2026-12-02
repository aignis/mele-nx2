/* SPDX-License-Identifier: GPL-3.0-or-later */
#define _GNU_SOURCE
#include <assert.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <sys/mman.h>
#include <unistd.h>

#define GUEST_SIZE UINT64_C(0xe0000000)
#define STRLEN_CAP UINT64_C(0x100000)

extern unsigned hle_guard_hits;
extern unsigned long long lift_tier2_counts[7];
extern uint64_t lift_fast_memcpy(uint8_t *,uint64_t,uint64_t,uint64_t);
extern uint64_t lift_fast_memmove(uint8_t *,uint64_t,uint64_t,uint64_t);
extern uint64_t lift_fast_memset(uint8_t *,uint64_t,uint64_t,uint64_t);
extern uint64_t lift_fast_wcscmp(uint8_t *,uint64_t,uint64_t,uint64_t);
extern uint64_t lift_fast_threadid(uint8_t *,uint64_t,uint64_t,uint64_t);
extern uint64_t lift_fast_timecounter(uint8_t *,uint64_t,uint64_t,uint64_t);
extern uint64_t lift_fast_memcmp(uint8_t *,uint64_t,uint64_t,uint64_t);
extern uint64_t lift_fast_strlen(uint8_t *,uint64_t,uint64_t,uint64_t);
extern uint64_t lift_fast_wcslen(uint8_t *,uint64_t,uint64_t,uint64_t);

unsigned hle_guard_hits;
static int current_slot(void) { return 7; }
int me1_current_slot(void) { return current_slot(); }
static uint64_t yielded_counter;
static unsigned hle_enters,hle_leaves;
void me1_time_yield(uint64_t value) { yielded_counter=value; }
void lift_hle_enter(void) { ++hle_enters; }
void lift_hle_leave(void) { ++hle_leaves; }

static uint64_t signed_byte_diff(unsigned a,unsigned b) {
    return (uint64_t)((int)a-(int)b);
}

int main(void) {
    const size_t page=(size_t)sysconf(_SC_PAGESIZE);
    const size_t reserve=(size_t)GUEST_SIZE+page;
    uint8_t *g=mmap(NULL,reserve,PROT_READ|PROT_WRITE,
                    MAP_PRIVATE|MAP_ANONYMOUS|MAP_NORESERVE,-1,0);
    assert(g!=MAP_FAILED);
    assert(mprotect(g+GUEST_SIZE,page,PROT_NONE)==0);

    /* Equality filter and exact signed first-byte difference, including all
       possible byte deltas and every 16-byte alignment. */
    const uint64_t a=0x2000,b=0x4000;
    for (unsigned x=0;x<256;x++) for (unsigned y=0;y<256;y++) {
        g[a]=(uint8_t)x; g[b]=(uint8_t)y;
        assert(lift_fast_memcmp(g,a,b,1)==signed_byte_diff(x,y));
    }
    for (unsigned align=0;align<16;align++) {
        uint64_t x=a+64+align,y=b+64+align;
        memset(g+x,0x71,96); memset(g+y,0x71,96);
        assert(lift_fast_memcmp(g,x,y,96)==0);
        g[x+95]=0; g[y+95]=255;
        assert(lift_fast_memcmp(g,x,y,96)==(uint64_t)-255);
        g[x+10]=255; g[y+10]=0;
        assert(lift_fast_memcmp(g,x,y,96)==255);
    }
    g[a]=0x20;g[a+1]=0x80;g[a+2]=0xff;
    g[b]=0x20;g[b+1]=0x81;g[b+2]=0;
    assert(lift_fast_memcmp(g,a,b,3)==(uint64_t)-1);
    assert(lift_fast_memcmp(g,a,b,0)==0);

    /* strnlen never searches past its 1 MiB cap; exact boundary sentinel
       behavior is retained for a shorter arena remainder. */
    memset(g+0x10000,0x41,(size_t)STRLEN_CAP+1);
    assert(lift_fast_strlen(g,0x10000,0,0)==STRLEN_CAP);
    g[0x10000+STRLEN_CAP]=0;
    assert(lift_fast_strlen(g,0x10000,0,0)==STRLEN_CAP);
    g[0x10000+17]=0;
    assert(lift_fast_strlen(g,0x10000,0,0)==17);
    g[GUEST_SIZE-1]=0;
    assert(lift_fast_strlen(g,GUEST_SIZE-1,0,0)==0);
    g[GUEST_SIZE-1]=0x7f;
    assert(lift_fast_strlen(g,GUEST_SIZE-1,0,0)==UINT64_MAX);
    g[GUEST_SIZE-2]=0x41;
    assert(lift_fast_wcslen(g,GUEST_SIZE-2,0,0)==1);
    g[GUEST_SIZE-2]=0;g[GUEST_SIZE-1]=0;
    assert(lift_fast_wcslen(g,GUEST_SIZE-2,0,0)==0);
    g[0xd001]=0x41;g[0xd002]=0;g[0xd003]=0;
    assert(lift_fast_wcslen(g,0xd001,0,0)==1);

    /* Native memcmp and strnlen must stop at a mapped object's last byte. */
    const uint64_t edge=0x800000;
    assert(mprotect(g+edge,page,PROT_NONE)==0);
    memset(g+edge-64,0x31,64); memset(g+0x9000,0x31,64);
    g[edge-1]=0x10;g[0x9000+63]=0x11;
    assert(lift_fast_memcmp(g,edge-64,0x9000,64)==(uint64_t)-1);
    g[edge-1]=0;
    assert(lift_fast_strlen(g,edge-1,0,0)==0);
    assert(mprotect(g+edge,page,PROT_READ|PROT_WRITE)==0);
    g[GUEST_SIZE-2]=0x80;g[GUEST_SIZE-1]=0xff;
    g[0xe000]=0x80;g[0xe001]=0xff;
    assert(lift_fast_memcmp(g,GUEST_SIZE-2,0xe000,2)==0);
    g[0xe001]=0;
    assert(lift_fast_memcmp(g,GUEST_SIZE-2,0xe000,2)==255);

    /* Neighboring routes retain their established return/byte semantics. */
    memset(g+0xa000,0,32); g[0xa000]=1;g[0xa001]=0x23;
    assert(lift_fast_memcpy(g,0xb000,0xa000,32)==0xb000);
    assert(memcmp(g+0xb000,g+0xa000,32)==0);
    assert(lift_fast_memmove(g,0xb001,0xb000,31)==0xb001);
    assert(lift_fast_memset(g,0xb100,0x1234,4)==0xb100);
    assert(g[0xb100]==0x34&&g[0xb103]==0x34);
    g[0xc000]=0x41;g[0xc001]=0;g[0xc002]=0;
    g[0xc100]=0x40;g[0xc101]=0;
    assert(lift_fast_wcscmp(g,0xc000,0xc100,0)==1);
    g[0xc000]=0x41;g[0xc001]=0;g[0xc100]=0x41;g[0xc101]=0;
    assert(lift_fast_wcslen(g,0xc000,0,0)==1);
    assert(lift_fast_threadid(g,0,0,0)==0x107);
    uint64_t counter=lift_fast_timecounter(g,0,0,0);
    assert(counter==yielded_counter&&hle_enters==1&&hle_leaves==1);

    unsigned guards=hle_guard_hits;
    assert(lift_fast_memcmp(g,GUEST_SIZE-1,0,2)==0);
    assert(hle_guard_hits==guards+1);
    guards=hle_guard_hits;
    assert(lift_fast_strlen(g,GUEST_SIZE,0,0)==0);
    assert(hle_guard_hits==guards+1);
    guards=hle_guard_hits;
    assert(lift_fast_wcslen(g,GUEST_SIZE-1,0,0)==0);
    assert(hle_guard_hits==guards+1);

    assert(munmap(g,reserve)==0);
    puts("T1981_FAST_LIBC_PASS memcmp=all-byte-deltas+alignments+guard strlen=cap+end+guard neighboring-routes=pass");
    return 0;
}
