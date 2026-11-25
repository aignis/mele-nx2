#define call_guest_cb t53_unused_callback
#define recomp_lookup_guest t53_unused_lookup
#define me1_yield t53_unused_yield
#define t52_token_live t53_token_live
#include "../t52_libc_publication/support.c"
#undef call_guest_cb
#undef recomp_lookup_guest
#undef me1_yield
#include "cases.h"
#include <stdatomic.h>
#include <sched.h>
#include <string.h>
_Thread_local int t53_role;
_Thread_local uint64_t t53_gsp=0x70000;
static _Thread_local unsigned cb_depth;
atomic_uint t53_callbacks,t53_comparisons,t53_ready,t53_allow,t53_waiter_yields;
static int32_t key(uint64_t p){int32_t k;memcpy(&k,guest+p,4);return k;}
void me1_yield(void){CHECK(!lift_sync_depth&&(!t53_token_live||!t53_token_live()));if(t53_role==2)atomic_fetch_add(&t53_waiter_yields,1);sched_yield();}
uint64_t t53_call(const char*n,uint64_t d,uint64_t s,uint64_t x,uint64_t c){uint64_t a[38]={0};a[7]=t53_gsp;a[5]=d;a[4]=s;a[3]=x;a[2]=c;return hle_dispatch(n,a);}
uint64_t t53_callback_body(uint64_t kind,uint64_t a,uint64_t b,uint64_t c,uint64_t gsp){
 CHECK(!lift_sync_depth&&(!t53_token_live||!t53_token_live()));uint64_t old=t53_gsp;t53_gsp=gsp;++cb_depth;uint64_t result;
 if(kind==1){
  atomic_fetch_add(&t53_comparisons,1);
  if(t53_current.reenter&&cb_depth==1){CHECK(t53_call("memset",0x24000,0x5a,4,0)==0x24000);CHECK(!t53_call("sceSysmoduleLoadModule",5,0,0,0));
   uint32_t pair[2]={2,1};memcpy(guest+0x25000,pair,8);CHECK(!t53_call("qsort",0x25000,2,4,0x1000));CHECK(key(0x25000)==1&&key(0x25004)==2);}
  result=(uint64_t)(int64_t)((key(a)>key(b))-(key(a)<key(b)));
 }else{
  CHECK(!a&&!c);atomic_fetch_add(&t53_callbacks,1);
  if(b==5){CHECK(t53_call("memset",0x24000,0x3c,4,0)==0x24000);CHECK(t53_call("_ZSt13_Execute_onceRSt9once_flagPFiPvS1_PS1_ES1_",0x26000,0x1100,0,0)==1);}
  if(b==6||b==7){if(t53_role!=2){atomic_store(&t53_ready,1);while(!atomic_load(&t53_allow))sched_yield();}}
  if(t53_callback_gate)t53_callback_gate();
  result=b==1?0:b==3?0x100000000ULL:b==4?UINT64_MAX:b==2?2:1;
 }
 --cb_depth;t53_gsp=old;return result;
}
#ifdef __aarch64__
extern void t53_guest_compare(void),t53_guest_once(void);
void *recomp_lookup_guest(uint64_t address){return address==0x1000?(void*)t53_guest_compare:address==0x1100?(void*)t53_guest_once:0;}
#else
void *recomp_lookup_guest(uint64_t address){return address==0x1000?(void*)1:address==0x1100?(void*)2:0;}
uint64_t call_guest_cb(void*f,uint64_t base,uint64_t fs,uint64_t sp,uint64_t a,uint64_t b,uint64_t c){CHECK(base==(uint64_t)guest&&!fs);return t53_callback_body((uint64_t)f,a,b,c,sp);}
#endif
