
#include <stdint.h>
#include <stdlib.h>
#include <assert.h>
#include <stdatomic.h>
#include <pthread.h>
#include <stdio.h>
#include <string.h>
uint8_t *guest;
#ifndef GNM_HEADER
#define GNM_HEADER "gnm-host.inc"
#endif
#include GNM_HEADER
static LiftMutex eq_lock=LIFT_NAMED_MUTEX_INITIALIZER(LIFT_LOCK_EQ,"test-equeue");
static _Atomic unsigned events,yields;
static _Atomic uint64_t ticks;
uint64_t lift_pm4_test_now_ns(void){return atomic_fetch_add(&ticks,1000000);}
void me1_yield(void){lift_sync_assert_unlocked();assert(atomic_load(&gnm_lock.service_owner.owner)!=lift_service_tid());yields++;}
int me1_has_runnable_other(void){return 0;}
int lift_videoout_label_pending(uint64_t p){(void)p;return 0;}
int64_t sh(uint64_t op,void* p){(void)op;(void)p;return -1;}
void me1_log(const char*s,uint64_t n){(void)s;(void)n;assert(atomic_load(&gnm_lock.service_owner.owner)==lift_service_tid());}
void me1_puts(const char*s){(void)s;}
uint64_t me1_heap_top(void){return 0x10000000;}
uint64_t me1_direct_top(void){return 0x40000000;}
void me1_equeue_signal_flip(int32_t h,uint64_t arg){
 (void)h;(void)arg;lift_sync_assert_unlocked();assert(atomic_load(&gnm_lock.service_owner.owner)!=lift_service_tid());
 lift_mutex_lock(&eq_lock);uint64_t a[38]={0},r;a[5]=0x70000;a[4]=7;a[3]=3;
 /* Caller-buffer PM4 writer must remain lock-free even under EQ rank 30. */
 assert(me1_gnm_dispatch("sceGnmDrawIndexAuto",a,&r));lift_mutex_unlock(&eq_lock);
 atomic_fetch_add(&events,1);lift_pm4_resume();
}
static void put32(uint64_t a,uint32_t v){memcpy(guest+a,&v,4);}static void put64(uint64_t a,uint64_t v){memcpy(guest+a,&v,8);}
static void* worker(void* p){unsigned id=(unsigned)(uintptr_t)p;uint64_t a[38]={0},r,table=0x1000+id*0x100,cmd=0x4000+id*0x100;
 put64(table,cmd);put32(table+32,20);put32(cmd,0xc0033700);put32(cmd+4,0x500);put32(cmd+8,0x8000+id*4);put32(cmd+12,0);put32(cmd+16,0xabcd0000+id);
 a[5]=1;a[4]=table;a[3]=table+32;
 for(int i=0;i<200;i++){assert(me1_gnm_dispatch("sceGnmSubmitAndFlipCommandBuffers",a,&r));assert(!r);}
 memset(a,0,sizeof(a));a[5]=1;
 for(int i=0;i<100;i++)me1_videoout_observe("SubmitFlip",a);
 return NULL;}
int main(){guest=calloc(1,64u*1024*1024);assert(guest);
 /* Exercise WAIT's yield path with the real PM4 pump and generated driver. */
 put32(0x9000,0xc0053c00);put32(0x9004,0x13);put32(0x9008,0x9500);put32(0x900c,0);put32(0x9010,1);put32(0x9014,0xffffffff);put32(0x9018,10);
 put64(0x9800,0x9000);put32(0x9900,28);uint64_t a[38]={0},r;a[5]=1;a[4]=0x9800;a[3]=0x9900;assert(me1_gnm_dispatch("sceGnmSubmitCommandBuffers",a,&r)&&!r);assert(yields);
 pthread_t t[4];for(uintptr_t i=0;i<4;i++)assert(!pthread_create(t+i,NULL,worker,(void*)i));for(int i=0;i<4;i++)assert(!pthread_join(t[i],NULL));lift_pm4_resume();
 assert(st_submits==801&&me1_gnm_flips==800&&vo_flips==400&&events==400);for(int i=0;i<4;i++){uint32_t v;memcpy(&v,guest+0x8000+i*4,4);assert(v==0xabcd0000u+(unsigned)i);}
 assert(!atomic_load(&gnm_lock.service_owner.owner));lift_sync_assert_unlocked();free(guest);
 puts("GNM PASS generated submit/process/observe, concurrent counters, unlocked PM4 yield + EQ callback, pure writer under EQ");}
