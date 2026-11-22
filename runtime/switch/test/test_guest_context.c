// Host/fiber ABI regression. Guest bodies below are explicit assembly test adapters.
#define _GNU_SOURCE
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <pthread.h>
#include "guest_context.h"
#ifdef __SWITCH__
#include <switch.h>
#endif
uint8_t *guest;
static unsigned errors,visits[3],callbacks,dispatches,hle_calls,externals;
static LiftGuestContext *seen[3],*main_cpu;
static void require(int ok,const char *what) {if(!ok){fprintf(stderr,"CONTEXT_FAIL %s\n",what);errors++;}}
int lift_arena_map(void){abort();}
long lift_arena_load_image(const char *p){(void)p;abort();}
void lift_arena_init_state(void){abort();}
void me1_threads_init(uint64_t);int me1_thread_create(uint64_t,uint64_t);
void me1_switch_to(int);void me1_yield(void);int me1_thread_join(int);
void lift_hle_enter(void);void lift_hle_leave(void);
extern uint64_t probe_guest_entry(void),probe_callback(void),probe_dispatch_target(void);
extern int probe_accessor(void *);
extern uint64_t call_guest_cb(void*,uint64_t,uint64_t,uint64_t,uint64_t,uint64_t,uint64_t);
extern uint64_t shim_ret,shim_args[],probe_saved_nzcv,probe_saved_sp,probe_saved_fs,probe_dispatch_nv,probe_callback_input_nv,probe_nested_nv;
extern unsigned probe_callback_seen;
int probe_check_registers(const uint64_t *state,void *expected,uint64_t x18) {
    int bad=0;
    for(int i=0;i<31;i++) {
        uint64_t want=i==16?(uint64_t)expected:i==18?x18:0x100u+i;
        if(state[i]!=want){fprintf(stderr,"REGISTER_FAIL x%d\n",i);bad++;}
    }
    const uint8_t *vec=(const uint8_t*)state+256;
    for(int i=0;i<32;i++)for(int j=0;j<16;j++)if(vec[i*16+j]!=i+1)bad++;
    require(state[96]==0xf0000000u,"accessor NZCV");
    require(state[97]==0x400000,"accessor FPCR");require(state[98]==1,"accessor FPSR");
    require(!bad,"accessor GPR/vector/x18");return bad!=0;
}
void *recomp_lookup_guest(uint64_t target) {
    if(target==1)return (void*)probe_guest_entry;
    if(target==0x1234)return (void*)probe_dispatch_target;
    if(target==0x5678)return NULL;
    fprintf(stderr,"UNEXPECTED_LOOKUP %llx\n",(unsigned long long)target);abort();
}
void me1_diag_block(uint64_t target) {
    require(target==0x1234||target==0x5678,"dispatcher RIP");dispatches++;
    LiftGuestContext *before=lift_guest_context_current();uint8_t pf=before->pf;
    me1_yield();require(lift_guest_context_current()==before&&before->pf==pf,"dispatch yield context");
}
int lift_diag_enabled(void){return getenv("ME1_PROBE_DIAG")!=NULL;}
void lift_diag_block(uint64_t target){me1_diag_block(target);}
void me1_dispatch_external_c(uint64_t target,uint64_t sp){
    require(target==0x5678&&sp!=0,"external dispatch RIP/SP");externals++;
    LiftGuestContext *owner=lift_guest_context_current();uint8_t pf=owner->pf;
    require(owner->of==1&&owner->cf==1&&owner->sf==1&&!owner->zf,"external flags materialized");
    me1_yield();require(lift_guest_context_current()==owner&&owner->pf==pf,"external yield owner");
    owner->pf=pf^1;owner->af=1;owner->df=1;__asm__ volatile("msr nzcv,xzr");shim_ret=0x1234;
}
void host_shim_hit(uint64_t tag) {
    hle_calls++;lift_hle_enter();
    LiftGuestContext *owner=lift_guest_context_current();uint8_t pf=owner->pf;uint64_t fs=shim_args[18];
    require(owner->arm_nzcv==(tag==1?0x90000000u:0x60000000u),"shim canonical incoming NZCV");
    require(owner->of==(tag==1)&&owner->sf==(tag==1)&&owner->cf==(tag==1)&&owner->zf==(tag==2),"HLE historical mirrors");
    me1_yield();require(lift_guest_context_current()==owner&&owner->pf==pf,"HLE yield owner");
    if(tag==1) {
    (void)call_guest_cb((void*)probe_callback,(uint64_t)guest,fs,0x5000000+fs*256,0,0,0);
    require(probe_callback_seen!=0,"callback executed");callbacks++;require(probe_callback_input_nv==0x90000000u&&probe_nested_nv==0x60000000u,"nested callback flags");
    }
    /* Deliberate callee corruption must be contained by the real HLE bridge. */
    owner->pf=pf^1;owner->af=1;owner->df=1;
    __asm__ volatile("msr nzcv,xzr");shim_ret=0x12345678;lift_hle_leave();
}
uint64_t probe_worker(uint64_t who) {
    require(who==1||who==2,"worker id");LiftGuestContext *cpu=lift_guest_context_current();
    seen[who]=cpu;require(cpu!=main_cpu,"fiber distinct from main");
    require(cpu->pf==0&&cpu->af==0&&cpu->df==0&&cpu->arm_nzcv==0x20000000u,"new/reused context initialized");
    const unsigned pf=who==1;
    cpu->pf=pf;cpu->af=0;cpu->df=0;
    for(int i=0;i<4;i++) {
        me1_yield();require(lift_guest_context_current()==cpu&&cpu->pf==pf,"fiber PF isolated");
        /* Actual dispatcher and HLE entries execute inside this guest adapter. */
        extern void probe_crossings(uint8_t*,uint64_t,uint64_t*);
        uint64_t observed[6];probe_crossings(guest,0x1000+who*0x200,observed);
        require(cpu->pf==pf&&cpu->af==0&&cpu->df==0,"HLE side flags restored");
        require(observed[0]==0x90000000u,"HLE canonical NZCV restored");
        require(observed[1]==0x5001000+(0x1000+who*0x200)*256,"shim consumes one guest return");
        require(observed[2]==0x1000+who*0x200,"FS remains numeric guest TLS");
        require(observed[3]==0x90000000u,"dispatcher NZCV");
        require(observed[4]==0x90000000u&&observed[5]==observed[1],"external bridge NZCV/SP restored");
        require(cpu->pf==pf&&cpu->af==0&&cpu->df==0&&cpu->of==1,"external side flags and OF restored");
        visits[who]++;
    }
    cpu->pf=1;cpu->af=1;return who;
}
static void *host_thread(void *unused) {
    (void)unused;LiftGuestContext *cpu=lift_guest_context_current();
    require(cpu!=main_cpu&&cpu->pf==0,"OS thread context isolated");cpu->pf=0;
    return NULL;
}
int main(void) {
#ifdef __SWITCH__
    fsdevMountSdmc();freopen("sdmc:/guest-context-result.txt","w",stdout);
    freopen("sdmc:/guest-context-errors.txt","w",stderr);setvbuf(stdout,NULL,_IONBF,0);
    puts("OS_THREAD_CASE PC_only; cooperative fibers and real Switch objects below");
#endif
    guest=calloc(1,0x8000000);if(!guest)return 2;
    me1_threads_init(0x1000);main_cpu=lift_guest_context_current();
    if(probe_accessor(main_cpu))return 3;
    main_cpu->pf=1;main_cpu->af=0;
#ifndef __SWITCH__
    pthread_t other;
    require(pthread_create(&other,NULL,host_thread,NULL)==0,"host thread creation");
    require(pthread_join(other,NULL)==0,"host thread join");require(main_cpu->pf==1,"main untouched by OS thread");
#endif
    int a=me1_thread_create(1,1),b=me1_thread_create(1,2);require(a==0&&b==1,"two slots");
    me1_switch_to(a);require(me1_thread_join(a)==1,"fiber1 result");require(me1_thread_join(b)==2,"fiber2 result");
    require(seen[1]!=seen[2],"fiber contexts distinct");
    int c=me1_thread_create(1,1);require(c==a,"slot reused");me1_switch_to(c);require(me1_thread_join(c)==1,"reused result");
    require(lift_guest_context_current()==main_cpu&&main_cpu->pf==1&&main_cpu->af==0,"main restored");
    require(visits[1]==8&&visits[2]==4&&callbacks==12&&dispatches==24&&hle_calls==24&&externals==12,"all crossings exercised");
    printf("GUEST_CONTEXT_ABI errors=%u accessor=all_GPR_vector_NZCV_FP fibers=3 callbacks=%u dispatches=%u HLE=%u external=%u reuse=1\n",errors,callbacks,dispatches,hle_calls,externals);
    free(guest);return errors?1:0;
}
