/* SPDX-License-Identifier: MIT */
#include "lift_gc_guard.h"
#include "lift_sync.h"
#include <string.h>
#include <time.h>
#include <stdatomic.h>
/* This lock is held only for gate bookkeeping, never across guest/GPU work. */
static LiftMutex gate=LIFT_MUTEX_INITIALIZER(100);
static LiftCond changed;
static int ready,exclusive;
static _Atomic int requested;
static unsigned active,pending_async;
static _Thread_local unsigned depth;
static _Thread_local int collecting;
static uint64_t generation;
struct Mapping {uint64_t begin,end,generation;};
static struct Mapping maps[1024];
static void lock(void){lift_mutex_lock(&gate);lift_cond_ensure(&changed,&ready);}
static void wait(void){if(lift_cond_wait_ns(&changed,&gate,UINT64_MAX))abort();}
void lift_gc_producer_enter(void){
 if(depth){if(depth==UINT32_MAX)abort();++depth;return;}
 if(collecting)abort();
 lift_sync_assert_unlocked();lock();while(requested)wait();++active;depth=1;lift_mutex_unlock(&gate);
}
void lift_gc_producer_leave(void){
 if(!depth)abort();if(--depth)return;
 lift_sync_assert_unlocked();lock();if(!active)abort();--active;lift_cond_broadcast(&changed);lift_mutex_unlock(&gate);
}
void lift_gc_checkpoint(void){
 if(depth!=1 || !atomic_load_explicit(&requested,memory_order_acquire))return;
 lift_sync_assert_unlocked();lock();
 if(requested){if(!active)abort();--active;lift_cond_broadcast(&changed);while(requested)wait();++active;}
 lift_mutex_unlock(&gate);
}
int lift_gc_collect_begin(uint64_t timeout_ns){
 if(depth||collecting)return 0;
 lift_sync_assert_unlocked();
 struct timespec now;clock_gettime(CLOCK_MONOTONIC,&now);uint64_t start=(uint64_t)now.tv_sec*1000000000ULL+now.tv_nsec;
 lock();if(requested){lift_mutex_unlock(&gate);return 0;}requested=1;
 while(active||pending_async){
  clock_gettime(CLOCK_MONOTONIC,&now);uint64_t elapsed=(uint64_t)now.tv_sec*1000000000ULL+now.tv_nsec-start;
  if(elapsed>=timeout_ns){requested=0;lift_cond_broadcast(&changed);lift_mutex_unlock(&gate);return 0;}
  int rc=lift_cond_wait_ns(&changed,&gate,timeout_ns-elapsed);if(rc && rc!=ETIMEDOUT)abort();
 }
 exclusive=1;collecting=1;lift_mutex_unlock(&gate);return 1;
}
void lift_gc_collect_end(void){
 if(!collecting)abort();lift_sync_assert_unlocked();lock();if(!exclusive||active)abort();exclusive=requested=collecting=0;lift_cond_broadcast(&changed);lift_mutex_unlock(&gate);
}
int lift_gc_exclusive(void){lock();int out=exclusive && !active && !pending_async;lift_mutex_unlock(&gate);return out;}
void lift_gc_mapping_unknown(void){if(!depth&&!collecting)abort();lock();memset(maps,0,sizeof(maps));if(++generation==0)abort();lift_mutex_unlock(&gate);}
void lift_gc_mapping_change(uint64_t a,uint64_t n,int mapped){
 if(!depth&&!collecting)abort();
 if(a<0x40000000ULL || !n || a>=0xe0000000ULL || n>0xe0000000ULL-a){lift_gc_mapping_unknown();return;}
 lock();if(++generation==0)abort();unsigned free_slot=1024;
 for(unsigned i=0;i<1024;i++){
  if(maps[i].generation && a<maps[i].end && maps[i].begin<a+n)maps[i].generation=0;
  if(!maps[i].generation)free_slot=i;
 }
 if(mapped && free_slot!=1024)maps[free_slot]=(struct Mapping){a,a+n,generation};
 /* Table full: no record is created for this new range. */
 lift_mutex_unlock(&gate);
}
uint64_t lift_gc_mapping_generation(uint64_t a,uint64_t n){
 if(!n||a>=0xe0000000ULL||n>0xe0000000ULL-a)return 0;
 lock();uint64_t out=0;for(unsigned i=0;i<1024;i++)if(maps[i].generation&&a>=maps[i].begin&&a<maps[i].end&&n<=maps[i].end-a){out=maps[i].generation;break;}lift_mutex_unlock(&gate);return out;
}
void lift_gc_note_hle(const char *name,const uint64_t *a,uint64_t result,const uint8_t *guest){
 if(!name||result)return;
 if(!strcmp(name,"sceKernelMapDirectMemory")||!strcmp(name,"sceKernelMapNamedDirectMemory")||!strcmp(name,"sceKernelMapFlexibleMemory")){
  uint64_t address=0;if(a[5]>=0xe0000000ULL || 8>0xe0000000ULL-a[5]){lift_gc_mapping_unknown();return;}memcpy(&address,guest+a[5],8);lift_gc_mapping_change(address,a[4],1);
 }else if(!strcmp(name,"sceKernelMunmap")||!strcmp(name,"sceKernelUnmapDirectMemory")||!strcmp(name,"sceKernelReleaseDirectMemory"))lift_gc_mapping_change(a[5],a[4],0);
 else if(!strcmp(name,"sceKernelBatchMap")||!strcmp(name,"sceKernelBatchMap2")||!strcmp(name,"sceKernelMmap"))lift_gc_mapping_unknown();
}

void lift_gc_async_begin(void){lock();if(pending_async==UINT32_MAX)abort();++pending_async;lift_mutex_unlock(&gate);}
void lift_gc_async_end(void){lock();if(!pending_async)abort();--pending_async;lift_cond_broadcast(&changed);lift_mutex_unlock(&gate);}
