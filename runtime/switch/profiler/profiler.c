#include "profiler.h"
#include <stdatomic.h>
#include <string.h>
typedef struct { uint64_t fn; uintptr_t sp; unsigned hle; } Frame;
typedef struct {
 atomic_flag lock;
 void *key;
 uint64_t generation,thread,coverage,overflows;
 unsigned depth,hle,armed,active;
 Frame stack[PF_DEPTH];
} Fiber;
static Fiber fibers[PF_FIBERS];
static atomic_flag registry=ATOMIC_FLAG_INIT;
static _Thread_local Fiber *current;
static _Thread_local uint64_t owner;
static int configured;
int pf_enabled __attribute__((visibility("hidden")));
#define enabled pf_enabled
static PfSample records[PF_RECORDS];
static size_t written;
static uint64_t lost;
static void lock(atomic_flag *p) { while(atomic_flag_test_and_set_explicit(p,memory_order_acquire)){} }
static void unlock(atomic_flag *p) { atomic_flag_clear_explicit(p,memory_order_release); }
int pf_configure(int on) {
 if(configured)return -1;
 enabled=!!on; configured=1;
 for(unsigned i=0;i<PF_FIBERS;i++)atomic_flag_clear(&fibers[i].lock);
 return 0;
}
void pf_activate(void *id,uint64_t thread) {
 if(!enabled)return;
 if(current){lock(&current->lock);current->active=0;unlock(&current->lock);}
 current=0;owner=thread;
 if(!id)return;
 lock(&registry);
 for(unsigned i=0;i<PF_FIBERS;i++)if(fibers[i].key==id || !fibers[i].key){
  Fiber *f=&fibers[i];lock(&f->lock);
  if(!f->key){f->key=id;f->generation=1;f->coverage=PF_UNROOTED;}
  /* Concurrent binding of one fiber is outside the scheduler contract. */
  if(f->active){f->coverage=PF_MISMATCH;unlock(&f->lock);break;}
  f->active=1;f->thread=thread;current=f;unlock(&f->lock);break;
 }
 unlock(&registry);
 if(!current)__atomic_fetch_add(&lost,1,__ATOMIC_RELAXED);
}
void pf_reset(void *id) {
 if(!enabled)return;
 lock(&registry);
 for(unsigned i=0;i<PF_FIBERS;i++)if(fibers[i].key==id){
  Fiber *f=&fibers[i];lock(&f->lock);
  f->generation++;f->depth=f->hle=f->armed=0;f->coverage=PF_UNROOTED;
  unlock(&f->lock);break;
 }
 unlock(&registry);
}
void pf_event(unsigned kind,uint64_t fn,uintptr_t sp) {
 if(!enabled || !current)return;
 Fiber *f=current;lock(&f->lock);
 if(f->thread!=owner || !f->active){f->coverage=PF_MISMATCH;goto out;}
 if(kind==PF_ROOT){
  f->depth=f->hle=0;f->armed=1;f->coverage=PF_UNROOTED;goto out;
 }
 if(kind==PF_END){f->depth=f->hle=f->armed=0;f->coverage=PF_INACTIVE;goto out;}
 if(kind==PF_UNKNOWN){f->armed=0;f->coverage=PF_EXIT;goto out;}
 if(kind==PF_CALLBACK){
  if(f->coverage==PF_VALID && f->depth && f->hle>f->stack[f->depth-1].hle)f->armed=2;
  else f->coverage=PF_MISMATCH;
  goto out;
 }
 if(kind==PF_HLE_IN){f->hle++;goto out;}
 if(kind==PF_HLE_OUT){
  if(!f->hle)f->coverage=PF_MISMATCH;else f->hle--;
  goto out;
 }
 if(kind==PF_TAIL){
  if(f->coverage==PF_VALID && (!f->depth || f->stack[f->depth-1].sp!=sp || f->stack[f->depth-1].hle!=f->hle))f->coverage=PF_MISMATCH;
  goto out;
 }
 if(kind==PF_ENTER){
  if(f->armed==1 && !f->depth && f->coverage==PF_UNROOTED){f->coverage=PF_VALID;f->armed=0;}
  else if(f->coverage!=PF_VALID)goto out;
  else if(!f->depth){f->coverage=PF_UNROOTED;goto out;}
  else {
   Frame *top=&f->stack[f->depth-1];
   if(f->hle!=top->hle && f->armed!=2){f->coverage=PF_MISMATCH;goto out;}
   if(sp>top->sp){f->coverage=PF_MISMATCH;goto out;}
   if(sp==top->sp){
    if(f->hle!=top->hle){f->coverage=PF_MISMATCH;goto out;}
    top->fn=fn;goto out; /* verified tail: same host return frame */
   }
  }
  f->armed=0;
  if(f->depth==PF_DEPTH){f->overflows++;f->coverage=PF_OVERFLOW;goto out;}
  f->stack[f->depth++]=(Frame){fn,sp,f->hle};
 } else if(kind==PF_RETURN){
  if(f->coverage!=PF_VALID)goto out;
  if(!f->depth){f->coverage=PF_MISMATCH;goto out;}
  Frame *top=&f->stack[f->depth-1];
  if(top->fn!=fn || top->sp!=sp || top->hle!=f->hle){f->coverage=PF_MISMATCH;goto out;}
  if(!--f->depth)f->coverage=PF_UNROOTED;
 } else f->coverage=PF_MISMATCH;
out: unlock(&f->lock);
}
void pf_sample(uint64_t ns) {
 if(!enabled)return;
 /* One sampler, preallocated append-only buffer. Failed try-lock means no attribution. */
 lock(&registry);
 for(unsigned i=0;i<PF_FIBERS;i++){
  Fiber *f=&fibers[i];if(!f->key)continue;
  PfSample s={.ns=ns,.fiber=i+1,.lost=__atomic_load_n(&lost,__ATOMIC_RELAXED)};
  if(atomic_flag_test_and_set_explicit(&f->lock,memory_order_acquire))s.coverage=PF_BUSY;
  else {
   s.thread=f->thread;s.generation=f->generation;s.depth=f->depth;s.overflows=f->overflows;
   s.coverage=f->active?f->coverage:PF_INACTIVE;
   if(s.coverage==PF_VALID && (!f->depth || f->hle!=f->stack[f->depth-1].hle))s.coverage=PF_HLE;
   if(s.coverage==PF_VALID)s.function=f->stack[f->depth-1].fn;
   unlock(&f->lock);
  }
  if(written<PF_RECORDS)records[written++]=s;else __atomic_fetch_add(&lost,1,__ATOMIC_RELAXED);
 }
 unlock(&registry);
}
size_t pf_records(const PfSample **out){*out=records;return written;}
uint64_t pf_lost(void){return __atomic_load_n(&lost,__ATOMIC_RELAXED);}
