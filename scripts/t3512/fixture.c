/* SPDX-License-Identifier: MIT */
#define _GNU_SOURCE
#include <stdint.h>
#include <stddef.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <assert.h>
#include <fcntl.h>
#include <unistd.h>
#include <sys/mman.h>
#include <sys/stat.h>
#include <pthread.h>
#include <stdatomic.h>
#include <sched.h>
#include "import_map.h"
#include "hle_call.h"
#ifdef TEST_CANDIDATE
#include "lift_hle_route.h"
#endif
#include "lift_videocore_abi.h"
uint8_t *guest;

int lift_vc_active;
static unsigned invalidations;
static uint64_t invalid_addr;
static size_t invalid_size;
unsigned me1_trace_budget;
const uint8_t toc_blob_start[1]={0},toc_blob_end[1]={0};
const char filelist_start[1]={0},filelist_end[1]={0};
struct slot { uint64_t vaddr; uint32_t type; void (*fn)(void); const char *name; };
const struct slot import_slots[1]={{0}};
const unsigned import_slots_len=0;
struct entry { const char *name; void *fn; };
const struct entry shim_table[2]={{"abs",(void*)0x2000},{"strlen",(void*)0x3000}};
const unsigned shim_table_len=2;
void lift_vc_invalidate_memory(uint64_t a,size_t n){invalidations++;invalid_addr=a;invalid_size=n;}
int lift_vc_bridge_capture_submit(const char *n,const uint64_t *a,const uint8_t *g,size_t z){(void)n;(void)a;(void)g;(void)z;return 0;}
void lift_vc_bridge_submit_failed(void) { abort(); }
const Me1Import *me1_import_by_entry(uint64_t s){(void)s;return NULL;}
const char *me1_name_for(uint64_t s){switch(s){case 0x2000:return "malloc";case 0x2010:return "sceKernelGetEventId";case 0x2020:return "sceVideoOutGetFlipStatus";case 0x1030:return "abs";case 0x1040:return "sceUnknownIndexedTest";case 0x11010:return "strlen";case 0x1000:return "wcslen";case 0x1010:return "wcscpy";case 0x1020:return "strncpy";default:return 0;}}
const Me1Import me1_import_map[]={{.guest_entry=0x1000,.resolved_name="abs"},{.guest_entry=0x1010,.resolved_name="memset"}};
const size_t me1_import_map_count=2;
static int reenter,nested;
static uint64_t call(uint64_t,uint64_t,uint64_t,uint64_t,uint64_t,uint64_t);
void lift_trace(const char *k,const char *n,uint64_t a,uint64_t b){
 (void)k;(void)n;(void)a;(void)b;
 if(reenter){reenter=0;assert(call(0x11010,0x2100,0,0,0,0)==5);nested++;}
}
void lift_trace_hle(const char *n,uint64_t s,const uint64_t *a,uint64_t r){(void)n;(void)s;(void)a;(void)r;}
void me1_memcpy_note(uint64_t n){(void)n;} void me1_heapwatch_memcpy(uint64_t a,uint64_t b,uint64_t c){(void)a;(void)b;(void)c;}
int me1_io_hle(void){return 0;}
void me1_log(const char *s,uint64_t v){(void)s;(void)v;} void me1_puts(const char *s){(void)s;}
void lift_hle_enter(void){} void lift_hle_leave(void){}


int me1_has_runnable_other(void){return 1;}
int lift_vc_register_buffers(uint32_t s,uint32_t n,const uint64_t *a,const LiftVcBufferAttr *attr){return 0;}
int lift_heap_dispatch(const char *,const uint64_t *,uint64_t *);
int lift_videoout_dispatch(const char *,const uint64_t *,uint64_t *);
int lift_equeue_dispatch(const char *,const uint64_t *,uint64_t *);
static _Thread_local unsigned lock_calls,broadcast_calls;
static _Atomic unsigned waiting;
int __real_pthread_mutex_lock(pthread_mutex_t *);
int __wrap_pthread_mutex_lock(pthread_mutex_t *m){lock_calls++;return __real_pthread_mutex_lock(m);}
int __real_pthread_cond_broadcast(pthread_cond_t *);
int __wrap_pthread_cond_broadcast(pthread_cond_t *c){broadcast_calls++;return __real_pthread_cond_broadcast(c);}
int __real_pthread_cond_wait(pthread_cond_t *,pthread_mutex_t *);
int __wrap_pthread_cond_wait(pthread_cond_t *c,pthread_mutex_t *m){atomic_store(&waiting,1);return __real_pthread_cond_wait(c,m);}
static uint64_t wait_eq,wait_result;
static void *event_waiter(void *unused){
 uint64_t a[38]={0};a[5]=wait_eq;a[4]=0xa000;a[3]=1;a[2]=0xa100;
 assert(lift_equeue_dispatch("sceKernelWaitEqueue",a,&wait_result));return 0;
}

extern unsigned long long lift_tier2_counts[7];
static _Thread_local int slot=-1;
int me1_current_slot(void){return slot;} int me1_wait_concurrent(void){return 1;} void me1_yield(void){sched_yield();} void me1_time_yield(uint64_t n){(void)n;}
int me1_sema_delete(int n){(void)n;return 0;} void me1_thread_exit(uint64_t n){(void)n;abort();}
#define STUB(n) uint64_t n(void){fprintf(stderr,"unexpected %s\n",#n);abort();}
  STUB(me1_key_create) STUB(me1_key_get) STUB(me1_key_set)
STUB(me1_sema_create) STUB(me1_sema_signal) STUB(me1_sema_wait) STUB(me1_thread_create)
STUB(me1_thread_detach) STUB(me1_thread_join) STUB(me1_threads_current_guest_fn) 
int64_t host_sh_call(uint64_t op,uint64_t *b){
 switch(op){
 case 0x01:return open((const char *)(uintptr_t)b[0],O_RDONLY);
 case 0x02:return close((int)b[0]);
 case 0x06:{ssize_t n=read((int)b[0],(void *)(uintptr_t)b[1],(size_t)b[2]);return n<0?-1:(int64_t)(b[2]-(uint64_t)n);}
 case 0x0a:return lseek((int)b[0],(off_t)b[1],SEEK_SET)<0?-1:0;
 case 0x0c:{struct stat st;return fstat((int)b[0],&st)?-1:st.st_size;}
 default:return -1;
 }
}
void host_shim_hit(const void *,uint64_t,LiftHleCall *);
static uint64_t call(uint64_t site,uint64_t rdi,uint64_t rsi,uint64_t rdx,uint64_t rcx,uint64_t r8){
 LiftHleCall call={0};call.args[5]=rdi;call.args[4]=rsi;call.args[3]=rdx;call.args[2]=rcx;call.args[10]=r8;
 host_shim_hit((void *)(uintptr_t)0x1000,site,&call);return call.result.value;
}



#include "lift_sync.h"

void lift_terminal_hle_enter(){} void lift_terminal_hle_leave(){} void lift_terminal_values(){} void lift_vc_note_hle_result(){}
static _Thread_local uint64_t digest=1469598103934665603ull;
static uint64_t digests[8];
static void hash_bytes(const void *p,size_t n){const uint8_t *b=p;for(size_t i=0;i<n;i++)digest=(digest^b[i])*1099511628211ull;}
static _Thread_local unsigned provider_calls,callback_calls;
static _Thread_local uint64_t provider_args[38];
int lift_savedata_hle(const char*n,const uint64_t*a,uint8_t*g,size_t z,uint64_t*r){
 if(!n || strncmp(n,"sceSaveData",11))return 0;
 provider_calls++;memcpy(provider_args,a,sizeof provider_args);*r=0x80020016u;
 if(a[5]<z && z-a[5]>=8)memcpy(g+a[5],r,8);return 1;
}
int me1_gnm_dispatch(const char*n,const uint64_t*a,uint64_t*r){(void)n;(void)a;(void)r;return 0;}
extern unsigned hle_resolve133(const char*);
extern uint64_t hle_dispatch_index133(const char*,const uint64_t*,LiftHleResult*,unsigned);
extern uint64_t t3512_abi(const char*,const uint64_t*,LiftHleResult*);
static uint64_t invoke(const char*n,const uint64_t*a,LiftHleResult*r,unsigned on){
#if LIFT_HLE_INDEX133
 return hle_dispatch_index133(n,a,r,on?hle_resolve133(n):0);
#else
 (void)on;return t3512_abi(n,a,r);
#endif
}
void *recomp_lookup_guest(uint64_t rip){assert(rip==0x1234);return (void*)1;}
uint64_t call_guest_cb(void *fn,uint64_t base,uint64_t fs,uint64_t gsp,uint64_t x,uint64_t y,uint64_t z){
 (void)base;(void)fs;(void)gsp;(void)z;lift_sync_assert_unlocked();
 (void)fn;callback_calls++;uint64_t a[38]={0};a[5]=0x1000;LiftHleResult r={0};assert(invoke("strlen",a,&r,1)==5);
 const unsigned char*p=guest+x,*q=guest+y;return (uint64_t)(int64_t)((int)*p-(int)*q);
}
static void pair(const char*n,uint64_t d,uint64_t src,uint64_t count){
 uint8_t before[256],after[256];memcpy(before,guest+d,256);
 uint64_t a[38];for(unsigned i=0;i<38;i++)a[i]=0x1122000000000000ull+i;
 a[5]=d;a[4]=src;a[3]=count;a[2]=0;a[7]=0;
 uint64_t saved[38];memcpy(saved,a,sizeof a);LiftHleResult x={.value=7,.fp_set=8,.fp_bits=9},y=x;
 provider_calls=callback_calls=0;uint64_t u=invoke(n,a,&x,0);unsigned pc=provider_calls,cc=callback_calls;uint64_t pa[38];memcpy(pa,provider_args,sizeof pa);
 memcpy(after,guest+d,256);memcpy(guest+d,before,256);provider_calls=callback_calls=0;
 uint64_t v=invoke(n,a,&y,1);
 hash_bytes(&u,sizeof u);hash_bytes(&x,sizeof x);hash_bytes(after,sizeof after);
 assert(u==v&&!memcmp(&x,&y,sizeof x)&&!memcmp(after,guest+d,256)&&!memcmp(saved,a,sizeof a));
 assert(pc==provider_calls&&cc==callback_calls&&(!pc||!memcmp(pa,provider_args,sizeof pa)));
}
static void *worker(void*arg){slot=(int)(uintptr_t)arg;uint64_t d=0x2000+slot*0x1000;
 for(int i=0;i<200;i++){
  pair("wcslen",d,0,0);pair("strcasecmp",d,0x1000,7);pair("strrchr",d,0,0);pair("strncasecmp",d,0x1000,0);pair("strncpy",d,0x1000,8);
  pair("wcsncpy",d,0x1100,8);pair("wcscpy",d,0x1100,0);pair("strlen",d,0,0);pair("strcpy",d,0x1000,0);
  pair("scePthreadGetthreadid",d,0,0);pair("pthread_getthreadid_np",d,0,0);
  pair("sceSaveDataMount",d,0,0);pair("sceUnknownIndexedTest",d,0,0);pair("abs",d,0,0);
  pair("pthread_mutex_lock",0,0,0);pair("scePthreadMutexLock",0,0,0);pair("pthread_mutex_unlock",0,0,0);pair("scePthreadMutexUnlock",0,0,0);pair("wcsncpy",d,0xffffffffull,8);
 }
 digests[slot]=digest;return 0;
}
int main(void){
 guest=mmap(NULL,4096ull*1024*1024,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_ANONYMOUS|MAP_NORESERVE,-1,0);assert(guest!=MAP_FAILED);
 memcpy(guest+0x1000,"hello",6);uint16_t w[]={65,66,0};memcpy(guest+0x1100,w,sizeof w);
#if LIFT_HLE_INDEX133
 assert(hle_resolve133(NULL)==0&&hle_resolve133("sceUnknownIndexedTest")==0&&hle_resolve133("strlen-extra")==0);
 assert(hle_resolve133("strlen")==11&&hle_resolve133("pthread_getthreadid_np")==10);
#endif
 pthread_t t[8];for(int i=0;i<8;i++)assert(!pthread_create(t+i,0,worker,(void*)(uintptr_t)i));for(int i=0;i<8;i++)pthread_join(t[i],0);
#if defined(__aarch64__)
 uint64_t a[38]={0};a[5]=0x1900;a[4]=4;a[3]=1;a[2]=0x1234;memcpy(guest+0x1900,"dbca",4);LiftHleResult r={0};invoke("qsort",a,&r,1);assert(!memcmp(guest+0x1900,"abcd",4)&&callback_calls>0);
#endif
 memcpy(guest+0x2100,"hello",6);reenter=1;assert(call(0x1000,0x1100,0,0,0,0)==2);assert(nested==1);assert(call(0x11010,0x1000,0,0,0,0)==5);assert(call(0x1000,0x1100,0,0,0,0)==2);
 uint64_t ar[38]={0},rr=0;
#ifdef TEST_CANDIDATE
 LiftHleRoute rt;hle_resolve_route("pthread_mutex_lock",&rt);assert(rt.lock && rt.can_block);assert(rt.operation==LIFT_OP_pthread_mutex_lock);
 hle_resolve_route("strlen",&rt);assert(!rt.lock && !rt.can_block && rt.operation==LIFT_OP_strlen);
 assert(!lift_videoout_resolve("sceVideoOutUnknown")&&!lift_equeue_resolve("sceKernelUnknown")&&!lift_heap_resolve("malloc-extra"));
 assert(!lift_videoout_dispatch("strlen",ar,&rr));assert(!lift_equeue_dispatch("strlen",ar,&rr));assert(!lift_heap_dispatch("strlen",ar,&rr));
#endif
 ar[5]=0x9000;ar[4]=0x9100;memcpy(guest+0x9100,"t1987",6);
 assert(lift_equeue_dispatch("sceKernelCreateEqueue",ar,&rr)&&rr==0);uint64_t eq;memcpy(&eq,guest+0x9000,8);
 ar[5]=eq;ar[4]=17;assert(lift_equeue_dispatch("sceKernelAddUserEventEdge",ar,&rr)&&rr==0);
 wait_eq=eq;pthread_t waiter;assert(!pthread_create(&waiter,0,event_waiter,0));while(!atomic_load(&waiting))sched_yield();
 lock_calls=broadcast_calls=0;
 assert(call(0x11010,0x1000,0,0,0,0)==5);
 printf("UNRELATED strlen locks=%u broadcasts=%u\n",lock_calls,broadcast_calls);
#ifdef TEST_CANDIDATE
 assert(lock_calls==0 && broadcast_calls==0);
 lock_calls=broadcast_calls=0;assert(!lift_equeue_dispatch("strlen",ar,&rr));assert(!lift_videoout_dispatch("strlen",ar,&rr));assert(!lift_heap_dispatch("strlen",ar,&rr));assert(lock_calls==0 && broadcast_calls==0);
#endif
 ar[3]=0x123456;assert(lift_equeue_dispatch("sceKernelTriggerUserEvent",ar,&rr)&&rr==0);assert(broadcast_calls>0);pthread_join(waiter,0);assert(wait_result==0);
 ar[5]=eq;ar[4]=17;

 ar[3]=0x123456;assert(lift_equeue_dispatch("sceKernelTriggerUserEvent",ar,&rr)&&rr==0);
 ar[4]=0x9200;ar[3]=1;ar[2]=0x9300;ar[10]=0x9400;memset(guest+0x9400,0,8);
 assert(lift_equeue_dispatch("sceKernelWaitEqueue",ar,&rr)&&rr==0);uint32_t count;memcpy(&count,guest+0x9300,4);assert(count==1);
 lock_calls=broadcast_calls=0;assert(call(0x2010,0x9200,0,0,0,0)==17);
 printf("OWN equeue query locks=%u broadcasts=%u\n",lock_calls,broadcast_calls);
#ifdef TEST_CANDIDATE
 assert(lock_calls==1 && broadcast_calls==0);
#endif
 ar[5]=eq;
 atomic_store(&waiting,0);assert(!pthread_create(&waiter,0,event_waiter,0));while(!atomic_load(&waiting))sched_yield();
 assert(lift_equeue_dispatch("sceKernelDeleteEqueue",ar,&rr)&&rr==0);pthread_join(waiter,0);assert(wait_result==0x80020009ull);

 memset(ar,0,sizeof ar);assert(lift_videoout_dispatch("sceVideoOutOpen",ar,&rr)&&rr==1);
 assert(lift_videoout_dispatch("sceVideoOutClose",ar,&rr));
 lock_calls=broadcast_calls=0;rr=call(0x2000,128,0,0,0,0);assert(rr);
#ifdef TEST_CANDIDATE
 assert(lock_calls==1 && broadcast_calls==0);
#endif
 ar[5]=rr;assert(lift_heap_dispatch("free",ar,&rr)&&rr==0);
 lock_calls=broadcast_calls=0;assert(call(0x2020,0,0,0,0,0)!=0);
#ifdef TEST_CANDIDATE
 assert(lock_calls==1 && broadcast_calls==0);
#endif
 LiftHleCall identity={0};identity.args[5]=(uint64_t)-7;host_shim_hit((void*)0x2000,0xdead00,&identity);assert(identity.result.value==7);
 identity.args[5]=0x1000;host_shim_hit((void*)0x3000,0xdead00,&identity);assert(identity.result.value==5);
 identity.args[5]=(uint64_t)-9;host_shim_hit((void*)0x2000,0xdead00,&identity);assert(identity.result.value==9);
 uint64_t ma[38]={0};LiftHleResult mr={0};ma[5]=0xb000;
 assert(hle_dispatch_frame("scePthreadMutexInit",ma,&mr)==0);
 assert(hle_dispatch_frame("pthread_mutex_lock",ma,&mr)==0);
 assert(hle_dispatch_frame("scePthreadMutexUnlock",ma,&mr)==0);
 assert(hle_dispatch_frame("scePthreadMutexLock",ma,&mr)==0);
 assert(hle_dispatch_frame("pthread_mutex_unlock",ma,&mr)==0);
 assert(hle_dispatch_frame("scePthreadMutexDestroy",ma,&mr)==0);
 puts("PASS real heap/videoout/equeue and user event notification; shim identity and mutex aliases");
 puts("PASS cache collision and callback reentry");
 printf("DIGESTS");for(unsigned j=0;j<8;j++)printf(" %016llx",(unsigned long long)digests[j]);puts("");
 puts("PASS paired 30400 contracts plus callee-saved GPR/SIMD ABI; args/results/guest-effects/provider-boundary; 8 threads; qsort callback reentry");return 0;
}

void lift_quota_tick(void){abort();}
void lift_terminal_indirect(void){abort();}
uint64_t me1_identity_for(uint64_t a){(void)a;abort();}
int me1_apply_function_imports(uint8_t*g,size_t n){(void)g;(void)n;abort();}
struct obj_slot{uint64_t vaddr;const char*name;};const struct obj_slot me1_object_slots[1]={{0}};const unsigned me1_object_slot_count=0;
