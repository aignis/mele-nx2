// Linux adapter for the existing PF/OF differential records. Runtime context ABI is real.
#define _GNU_SOURCE
#include <stdio.h>
#include <stdlib.h>
#include <signal.h>
#include <setjmp.h>
#include <sys/mman.h>
#include "guest_context.h"
#include "harness.h"
extern const uint64_t lt_count __asm__("_lt_count");
extern void (*const lt_table[])(DtState *, uint64_t) __asm__("_lt_table");
extern const uint64_t lt_regsets[][17] __asm__("_lt_regsets");
static sigjmp_buf recovery;
static volatile sig_atomic_t fault;
static void handler(int sig) { fault=sig==SIGILL?1:2; siglongjmp(recovery,1); }
int main(int argc,char **argv) {
    if(argc!=2)return 2;
    void *scr=mmap((void*)DT_SCRATCH_BASE,DT_SCRATCH_SIZE,PROT_READ|PROT_WRITE,
                   MAP_PRIVATE|MAP_ANONYMOUS|MAP_FIXED_NOREPLACE,-1,0);
    if(scr==MAP_FAILED)return 3;
    signal(SIGILL,handler);signal(SIGSEGV,handler);signal(SIGBUS,handler);
    FILE *file=fopen(argv[1],"wb");if(!file)return 4;
    LiftGuestContext context;unsigned faults=0,selected=0;
    for(unsigned test=0;test<lt_count;test++)for(unsigned trial=0;trial<DT_TRIALS;trial++) {
        DtResult result={0};memset(scr,0,DT_SCRATCH_SIZE);
        dt_make_state(&result.st,scr,test,trial,0,lt_regsets[test]);
        lift_guest_context_reset(&context);lift_guest_context_activate(&context);
        context.mxcsr=result.st.mxcsr;context.fpu_cw=result.st.fcw;
        context.df=result.st.flags>>10&1;context.pf=result.st.flags>>2&1;
        context.af=result.st.flags>>4&1;context.fpu_top=result.st.ftop;
        for(int i=0;i<8;i++)context.fpu_stack[(result.st.ftop+i)&7]=result.st.st[i];
        /* Unselected historical templates retain their historical ABI, not claimed fixed.
         * Selected regenerated blocks must work with the actual numeric TCB self slot. */
        int is_selected=test==335||test==339||test==340||test==341||test==343||test==344||test==345;
        uintptr_t slot=is_selected?DT_FAKE_TCB:(uintptr_t)&context;
        memcpy((char*)scr+DT_FAKE_TCB-DT_SCRATCH_BASE+0x70,&slot,8);
        DtState state=result.st;fault=0;
        if(!sigsetjmp(recovery,1))lt_table[test](&state,DT_FAKE_TCB);
        __asm__ volatile("msr fpcr,xzr");
        if(fault){result.status=fault;faults++;}
        else {
            result.st=state;result.st.mxcsr=context.mxcsr;
            result.st.flags=(result.st.flags&~0x400ULL)|((uint64_t)context.df<<10);
            result.st.ftop=context.fpu_top&7;
            for(int i=0;i<8;i++)result.st.st[i]=context.fpu_stack[(result.st.ftop+i)&7];
            result.st.fcw=context.fpu_cw;
            result.st.fsw=(context.fpu_sw&~0x3800)|(result.st.ftop<<11);result.st.ftag=0xff;
        }
        if(is_selected) {
            uintptr_t after;memcpy(&after,(char*)scr+DT_FAKE_TCB-DT_SCRATCH_BASE+0x70,8);
            if(after!=DT_FAKE_TCB)return 5;
            selected++;
        }
        memcpy(result.mem,(char*)scr+DT_MEM_TARGET-DT_SCRATCH_BASE-32,DT_MEM_WINDOW);
        if(fwrite(&result,sizeof result,1,file)!=1)return 6;
    }
    if(fclose(file))return 7;
    printf("HOST_CONTEXT_BLOCKS records=%llu selected=%u faults=%u FS70=numeric_self\n",
           (unsigned long long)lt_count*DT_TRIALS,selected,faults);
    return faults?1:0;
}
