/* Extended execution of E2's real-emitter MMX probe, in normal Linux memory.
 * This is not a hand-written replacement for the emitted operation. p0..p9
 * come exclusively from LiftInstructionToBuf through TestWriteEmittedProbe. */
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include "pkg/runtime/core/recomp_context.h"

_Static_assert(offsetof(GuestContext, mmx) == 0x2f0, "emitter/context MMX ABI");
extern void p0(void),p1(void),p2(void),p3(void),p4(void),p5(void),p6(void),p7(void),p8(void),p9(void);
static uint8_t mem[0x3000] __attribute__((aligned(16)));
static GuestContext ctx;
#define CLB "x0","x1","x2","x3","x4","x5","x6","x7","x8","x9","x10","x11","x12","x13","x14","x15","x16","x17","x18","x19","x27","x28","x30","v16","v17","v18","memory"

static void call_block(void (*f)(void),uint64_t rax) {
    const uint64_t context=(uint64_t)&ctx;memcpy(mem+0x70,&context,8);
    __asm__ volatile("mov x19,%0\n\tmov x27,#0\n\tmov x28,%1\n\tblr %2"
                     ::"r"(rax),"r"((uint64_t)mem),"r"(f):CLB);
}

static int vector_guard(void (*f)(void)) {
    const uint64_t before[6]={0x0123456789abcdefULL,0xfedcba9876543210ULL,
        0x1122334455667788ULL,0x8877665544332211ULL,0xffff0000ffff0000ULL,0x80007fff0001ffffULL};
    uint64_t after[6]={0};const uint64_t context=(uint64_t)&ctx;memcpy(mem+0x70,&context,8);
    __asm__ volatile("ldp q16,q17,[%0]\n\tldr q18,[%0,#32]\n\t"
                     "mov x19,#0\n\tmov x27,#0\n\tmov x28,%2\n\tblr %3\n\t"
                     "stp q16,q17,[%1]\n\tstr q18,[%1,#32]"
                     ::"r"(before),"r"(after),"r"((uint64_t)mem),"r"(f):CLB);
    return !memcmp(before,after,sizeof before);
}

static uint64_t high(uint64_t a,uint64_t b,int sign) {
    uint64_t out=0;
    for(unsigned lane=0;lane<4;++lane) {
        int64_t x=(a>>(lane*16))&65535,y=(b>>(lane*16))&65535;
        if(sign){if(x&32768)x-=65536;if(y&32768)y-=65536;}
        out|=(((uint64_t)(x*y)>>16)&65535)<<(lane*16);
    }
    return out;
}

int main(void) {
    const uint64_t av[4]={0xffff80007fff0001ULL,0x8000ffff0001ffffULL,0xffff0000ffff0000ULL,0x123480007fffabcdULL};
    const uint64_t bv[4]={0xffff80008000ffffULL,0x7fff8000ffff0002ULL,0xffff0000ffff0000ULL,0xfedc7fff80001234ULL};
    void (*blocks[2][5])(void)={{p0,p2,p1,p3,p6},{p4,p7,p5,p8,p9}};
    unsigned cases=0,unaligned=0,guards=0;
    for(unsigned sign=0;sign<2;++sign)for(unsigned mode=0;mode<5;++mode)
    for(unsigned trial=0;trial<4;++trial)for(unsigned align=0;align<((mode==1||mode==3)?2u:1u);++align) {
        const unsigned dst=mode==2?1:mode==3?7:0;
        for(unsigned r=0;r<8;++r)ctx.mmx[r]=0xa123456789ab0000ULL+r;
        ctx.mmx[dst]=av[trial];if(mode!=2)ctx.mmx[1]=bv[trial];
        uint64_t previous[8];memcpy(previous,ctx.mmx,sizeof previous);
        const uint64_t source=mode==2?av[trial]:bv[trial],address=0x1000+align;
        memcpy(mem+address,&source,8);
        int preserved=1;
        if(mode==4){preserved=vector_guard(blocks[sign][mode]);++guards;}
        else call_block(blocks[sign][mode],address);
        const uint64_t want=high(av[trial],source,sign),got=ctx.mmx[dst];
        if(!preserved||got!=want){fprintf(stderr,"MMX_LINUX_FAIL sign=%u mode=%u trial=%u align=%u got=%016llx want=%016llx guard=%d\n",sign,mode,trial,align,(unsigned long long)got,(unsigned long long)want,preserved);return 1;}
        for(unsigned r=0;r<8;++r)if(r!=dst&&ctx.mmx[r]!=previous[r])return 2;
        uint64_t memory;memcpy(&memory,mem+address,8);if(memory!=source)return 3;
        printf("%u %u %u %u %016llx\n",sign,mode,trial,align,(unsigned long long)got);
        ++cases;unaligned+=align;
    }
    printf("MMX_LINUX_PASS cases=%u unaligned=%u guards_q16_q17_q18=%u other_MMX_and_memory=preserved\n",cases,unaligned,guards);
    return 0;
}
