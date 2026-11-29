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
const char *me1_name_for(uint64_t s){switch(s){case 0x1030:return "abs";case 0x1040:return "sceUnknownIndexedTest";case 0x11010:return "strlen";case 0x1000:return "wcslen";case 0x1010:return "wcscpy";case 0x1020:return "strncpy";default:return 0;}}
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
int lift_videoout_dispatch(const char*n,const uint64_t*a,uint64_t*r){return 0;}
int lift_equeue_dispatch(const char*n,const uint64_t*a,uint64_t*r){return 0;}
static _Thread_local int slot=-1;
int me1_current_slot(void){return slot;} int me1_wait_concurrent(void){return 1;} void me1_yield(void){sched_yield();} void me1_time_yield(uint64_t n){(void)n;}
int me1_sema_delete(int n){(void)n;return 0;} void me1_thread_exit(uint64_t n){(void)n;abort();}
#define STUB(n) uint64_t n(void){fprintf(stderr,"unexpected %s\n",#n);abort();}
STUB(call_guest_cb) STUB(me1_gnm_dispatch) STUB(me1_key_create) STUB(me1_key_get) STUB(me1_key_set)
STUB(me1_sema_create) STUB(me1_sema_signal) STUB(me1_sema_wait) STUB(me1_thread_create)
STUB(me1_thread_detach) STUB(me1_thread_join) STUB(me1_threads_current_guest_fn) STUB(recomp_lookup_guest)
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


extern unsigned long hle_test_comparisons;
static void compare(const char *name,uint64_t d,uint64_t src,uint64_t n){
 HleImportDescriptor desc;hle_import_resolve(name,&desc);assert(desc.index);
 uint8_t before[128],after[128]; memcpy(before,guest+0x2000,128);
 uint64_t a[19]={0};a[5]=d;a[4]=src;a[3]=n;LiftHleResult x={0},y={0};
 hle_test_comparisons=0;uint64_t r=hle_dispatch_frame(name,a,&x);unsigned long before_comparisons=hle_test_comparisons;memcpy(after,guest+0x2000,128);memcpy(guest+0x2000,before,128);
 hle_test_comparisons=0;uint64_t t=hle_dispatch_indexed(&desc,a,&y);
 assert(r==t && !memcmp(&x,&y,sizeof x) && !memcmp(after,guest+0x2000,128));
 assert(hle_test_comparisons==0);
 printf("EQUIVALENT %s before_comparisons=%lu comparisons=0 ret=%llu\n",name,before_comparisons,(unsigned long long)t);
}
extern uint64_t test_enter_trampoline(uint8_t*,uint64_t,uint64_t,uint64_t,uint64_t);
extern uintptr_t lift_fast_tbl[];
extern uint64_t lift_fast_plt_base,lift_fast_tbl_count;
extern unsigned lift_fast_hle_enabled,lift_fast_trace_left;
extern uint64_t lift_fast_memset(uint8_t*,uint64_t,uint64_t,uint64_t);
static uint64_t fast_fallback(uint8_t*g,uint64_t a,uint64_t b,uint64_t c){return UINT64_MAX;}
static _Atomic int wait_started,wait_done;
static void *contended(void *unused){
 (void)unused;slot=1;HleImportDescriptor d;hle_import_resolve("pthread_mutex_lock",&d);
 uint64_t a[19]={0};a[5]=0x2400;LiftHleResult result={0};atomic_store(&wait_started,1);
 assert(hle_dispatch_indexed(&d,a,&result)==0);hle_import_resolve("pthread_mutex_unlock",&d);
 assert(hle_dispatch_indexed(&d,a,&result)==0);atomic_store(&wait_done,1);return NULL;
}
static void object_wait_regression(void){
 HleImportDescriptor lock,unlock;hle_import_resolve("pthread_mutex_lock",&lock);hle_import_resolve("pthread_mutex_unlock",&unlock);
 uint64_t a[19]={0};a[5]=0x2400;LiftHleResult result={0};assert(lock.can_block);
 assert(hle_dispatch_indexed(&lock,a,&result)==0);pthread_t worker;assert(!pthread_create(&worker,NULL,contended,NULL));
 while(!atomic_load(&wait_started))sched_yield();usleep(20000);assert(!atomic_load(&wait_done));
 a[5]=0x2408;assert(hle_dispatch_indexed(&lock,a,&result)==0);assert(hle_dispatch_indexed(&unlock,a,&result)==0);
 usleep(20000);assert(!atomic_load(&wait_done));a[5]=0x2400;assert(hle_dispatch_indexed(&unlock,a,&result)==0);
 assert(!pthread_join(worker,NULL));assert(atomic_load(&wait_done));puts("PASS indexed-object-mutex-wait unrelated-unlock");
}
int main(void){
 guest=mmap(0,0xe0000000ULL,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_ANONYMOUS|MAP_NORESERVE,-1,0);assert(guest!=MAP_FAILED);
 memcpy(guest+0x2100,"Alpha",6);uint16_t w[]={65,98,0};memcpy(guest+0x2200,w,sizeof w);
 compare("strlen",0x2100,0,0);compare("strcpy",0x2000,0x2100,0);compare("strncpy",0x2000,0x2100,9);
 compare("wcslen",0x2200,0,0);compare("wcscpy",0x2000,0x2200,0);compare("wcsncpy",0x2000,0x2200,7);
 compare("strcasecmp",0x2100,0x2100,0);compare("scePthreadGetthreadid",0,0,0);compare("pthread_getthreadid_np",0,0,0);
 compare("strncpy",0xe0000000ULL,0x2100,8);compare("wcsncpy",0x2000,0x2200,UINT64_MAX);
 const char*locks[]={"scePthreadMutexLock","pthread_mutex_lock"};const char*unlocks[]={"scePthreadMutexUnlock","pthread_mutex_unlock"};
 for(int i=0;i<2;i++){HleImportDescriptor l,u;hle_import_resolve(locks[i],&l);hle_import_resolve(unlocks[i],&u);uint64_t a[19]={0};a[5]=0x2300+i*8;LiftHleResult r={0};
 assert(hle_dispatch_frame(locks[i],a,&r)==0);assert(hle_dispatch_frame(unlocks[i],a,&r)==0);
 hle_test_comparisons=0;assert(hle_dispatch_indexed(&l,a,&r)==0);assert(hle_dispatch_indexed(&l,a,&r)==0);assert(hle_dispatch_indexed(&u,a,&r)==0);assert(hle_dispatch_indexed(&u,a,&r)==0);assert(!hle_test_comparisons);}
 object_wait_regression();
 HleImportDescriptor fallback;hle_import_resolve("abs",&fallback);assert(!fallback.index);uint64_t a[19]={0};a[5]=-17;LiftHleResult r={0};assert(hle_dispatch_indexed(&fallback,a,&r)==17);
 /* Reenter after cache resolution and overwrite the same bucket. */
 reenter=1;assert(call(0x1000,0x2200,0,0,0,0)==2);assert(nested==1);
 /* Three distinct sites share one shim. Warm each; then require zero repeated comparisons. */
 assert(call(0x1000,0x2200,0,0,0,0)==2);assert(call(0x1010,0x2000,0x2200,0,0,0)==0x2000);assert(call(0x1020,0x2000,0x2100,6,0,0)==0x2000);
 hle_test_comparisons=0;
 for(int i=0;i<20;i++){assert(call(0x1000,0x2200,0,0,0,0)==2);assert(call(0x1010,0x2000,0x2200,0,0,0)==0x2000);assert(call(0x1020,0x2000,0x2100,6,0,0)==0x2000);}
 assert(!hle_test_comparisons);lift_fast_trace_left=0;lift_fast_hle_enabled=1;lift_fast_plt_base=0x1000;lift_fast_tbl_count=3;
 lift_fast_tbl[0]=(uintptr_t)lift_fast_memset;
 assert(test_enter_trampoline(guest,0x1000,0x2040,90,4)==0x2040);assert(!memcmp(guest+0x2040,"ZZZZ",4));
 lift_fast_tbl[0]=(uintptr_t)fast_fallback|1;
 assert(test_enter_trampoline(guest,0x1000,0x2200,0,0)==2);
 /* Switching the shim at an already warm site invalidates descriptor + flags. */
 assert(call(0x1030,(uint64_t)-17,0,0,0,0)==17);
 LiftHleCall dyn={0};dyn.args[5]=(uint64_t)-17;
 host_shim_hit((void*)0x2000,0x1050,&dyn);assert(dyn.result.value==17);
 dyn.args[5]=0x2100;host_shim_hit((void*)0x3000,0x1050,&dyn);assert(dyn.result.value==5);
 dyn.args[5]=(uint64_t)-19;host_shim_hit((void*)0x2000,0x1050,&dyn);assert(dyn.result.value==19);
 extern unsigned me1_unimpl_count;extern const char *me1_unimpl_last;
 unsigned before_unknown=me1_unimpl_count;
 assert(call(0x1040,0,0,0,0,0)==0x8002004Eull);
 assert(call(0x1040,0,0,0,0,0)==0x8002004Eull);
 assert(me1_unimpl_count==before_unknown+2 && !strcmp(me1_unimpl_last,"sceUnknownIndexedTest"));
 HleImportDescriptor unknown;hle_import_resolve("sceUnknownIndexedDirect",&unknown);assert(!unknown.index);
 assert(hle_dispatch_indexed(&unknown,a,&r)==hle_dispatch_frame(unknown.name,a,&r));
 hle_import_resolve(NULL,&unknown);assert(!unknown.index && !unknown.lock && !unknown.can_block);
 assert(hle_dispatch_indexed(&unknown,a,&r)==0);
 assert(hle_dispatch_indexed(NULL,a,&r)==0);
 /* FAST_HLE can change without invalidating the general-route cache. */
 lift_fast_hle_enabled=0;assert(test_enter_trampoline(guest,0x1000,0x2200,0,0)==2);
 lift_fast_hle_enabled=1;lift_fast_tbl[0]=(uintptr_t)lift_fast_memset;
 assert(test_enter_trampoline(guest,0x1000,0x2040,89,3)==0x2040);assert(!memcmp(guest+0x2040,"YYY",3));
 lift_fast_tbl[0]=(uintptr_t)fast_fallback|1;assert(test_enter_trampoline(guest,0x1000,0x2200,0,0)==2);
 puts("PASS dynamic-fast-hle changed-shim unknown-imports unresolved-descriptor");
 puts("PASS aliases recursive-locks fallback shared-shim cache comparisons=0");return 0;
}
