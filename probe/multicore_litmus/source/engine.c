#include "engine.h"
#include "platform.h"
#include "label_access.h"
#include <stdatomic.h>
#include <stdlib.h>
#include <string.h>
#include <stddef.h>

typedef struct {_Alignas(128) uint64_t data;_Alignas(128) uint64_t flag;_Alignas(128) uint64_t ack;} Cell;
_Static_assert(offsetof(Cell,flag)==128 && offsetof(Cell,ack)==256,"B1 assembly ABI");
typedef struct {uint64_t flag,data;} Obs;
unsigned lift_fast_diag_block,recomp_sample_enabled;
_Thread_local unsigned lift_quota_left=0xffffffffu;
#if defined(__aarch64__)
extern void b1_publish_weak(Cell*,uint64_t),b1_publish_release(Cell*,uint64_t),b1_publish_fenced(Cell*,uint64_t);
extern Obs b1_observe_weak(Cell*),b1_observe_acquire(Cell*),b1_observe_fenced(Cell*);
extern void b2_publish(uint64_t,uintptr_t);
extern uint64_t b2_read(uint64_t),target_a(void),target_b(void);
extern unsigned char recomp_indirect_cache[];

#else
/* Host MODEL only. ARM/QEMU/Switch builds use the exact assembly helpers. */
static void b1_publish_weak(Cell*c,uint64_t v){__atomic_store_n(&c->data,v,__ATOMIC_RELAXED);__atomic_store_n(&c->flag,v,__ATOMIC_RELAXED);}
static void b1_publish_release(Cell*c,uint64_t v){__atomic_store_n(&c->data,v,__ATOMIC_RELAXED);__atomic_store_n(&c->flag,v,__ATOMIC_RELEASE);}
static void b1_publish_fenced(Cell*c,uint64_t v){b1_publish_release(c,v);}
static Obs b1_observe_weak(Cell*c){Obs o={__atomic_load_n(&c->flag,__ATOMIC_RELAXED),__atomic_load_n(&c->data,__ATOMIC_RELAXED)};return o;}
static Obs b1_observe_acquire(Cell*c){Obs o={__atomic_load_n(&c->flag,__ATOMIC_ACQUIRE),__atomic_load_n(&c->data,__ATOMIC_RELAXED)};return o;}
static Obs b1_observe_fenced(Cell*c){return b1_observe_acquire(c);}
static atomic_flag model_lock=ATOMIC_FLAG_INIT;
static _Atomic uint64_t model_key,model_target,model_seq;
static uint64_t target_a(void){return 0x1111;}static uint64_t target_b(void){return 0x2222;}
static void b2_publish(uint64_t key,uintptr_t target){if(atomic_flag_test_and_set(&model_lock))return;atomic_fetch_add(&model_seq,1);atomic_store(&model_key,key);atomic_store(&model_target,target);atomic_fetch_add(&model_seq,1);atomic_flag_clear(&model_lock);}
static uint64_t b2_read(uint64_t key){
#ifdef MC_T38_PENDING
 if(lift_quota_left<=1)return 0;
 lift_quota_left--;
#endif
uint64_t a=atomic_load(&model_seq),k=atomic_load(&model_key),t=atomic_load(&model_target),b=atomic_load(&model_seq);if((a&1)||a!=b||k!=key||!t)return 0;return ((uint64_t(*)(void))(uintptr_t)t)();}
#endif

static int cores[2],initialized;
#ifdef MC_T38_PENDING
static const char *names[MC_PHASES]={"T38_B1_INDEX_Q","T38_B1_INDEX_BYTE","T38_B2_TLS_QUOTA","T38_B3_STORE32","T38_B3_WRITE_DATA_MIDDLE","T38_B3_WHOLE64_CLOCK"};
#define CACHE_PHASE 2
#else
#define CACHE_PHASE 3
static const char *names[MC_PHASES]={"B1_WEAK","B1_STLR_LDAPR","B1_DMB","B2_REAL_MACROS","B3_ALIGNED_HALVES","B3_SPLIT_LOW_COMMIT","HORIZON_EQUAL_PRIORITY"};
#endif
typedef struct State State;
typedef struct {State*s;int role;PThread thread;MCWorkerResult result;} Worker;
struct State {
 Cell cell;
 _Alignas(128) unsigned char indexed[512];
 _Alignas(128) unsigned char labels[16];
 _Alignas(128) uint64_t payload,ack[2];
 atomic_uint ready,done,start,stop;
 atomic_int error;
 uint64_t deadline,frequency;
 int phase,n,requested_priority;
 Worker workers[4];
};
static void fault(State*s,int error){int z=0;atomic_compare_exchange_strong(&s->error,&z,error);atomic_store(&s->stop,1);}
static int keep(Worker*w,uint64_t *polls){
 if(atomic_load_explicit(&w->s->stop,memory_order_relaxed))return 0;
 if((++*polls&255)==0){
  if(p_ticks()>=w->s->deadline)return 0;
  if(w->s->phase==CACHE_PHASE || w->s->phase>=3)p_yield();
 }
 return 1;
}
static void witness(Worker*w,int kind,uint64_t expected,uint64_t observed,uint64_t aux){
 if(!w->result.first_kind){w->result.first_kind=kind;w->result.first_expected=expected;w->result.first_observed=observed;w->result.first_aux=aux;}
}
#ifndef MC_T38_PENDING
static void b1(Worker*w){
 State*s=w->s;uint64_t polls=0,last=0;
 void(*pub)(Cell*,uint64_t)=s->phase==0?b1_publish_weak:s->phase==1?b1_publish_release:b1_publish_fenced;
 Obs(*read)(Cell*)=s->phase==0?b1_observe_weak:s->phase==1?b1_observe_acquire:b1_observe_fenced;
 /* Monotonic streaming MP: later data is legal, older data after a new flag
  * is not. No resets/acks or per-iteration rendezvous can mask the ordering.
  * Count sampled loops separately from distinct flag advances. */
 for(uint64_t seq=1;seq<=UINT64_C(1000000000) && keep(w,&polls);seq++){
  if(w->role==0)pub(&s->cell,seq);
  else {
   if(atomic_load_explicit(&s->done,memory_order_acquire))break; /* exclude post-writer tail */
   Obs o=read(&s->cell);
   if(o.flag){
    w->result.samples++;
    if(o.flag!=last){w->result.hits++;last=o.flag;}
#ifdef MC_INJECT_MP
    if(s->phase==1)o.data=o.flag-1;
#endif
    if(o.data<o.flag){witness(w,1,o.flag,o.data,seq);w->result.mp_bad++;}
   }
  }
  w->result.iterations=seq;
 }
}
static void b2(Worker*w){
 uint64_t a=0x1000,b=a+1,polls=0;while(((a^(a>>12))&4095)!=((b^(b>>12))&4095))b++;
 while(keep(w,&polls)){
  unsigned k=(w->result.iterations+w->role)&1;
  if(w->role<2)b2_publish(k?b:a,(uintptr_t)(k?target_b:target_a));
  else {uint64_t v=b2_read(k?b:a);
#ifdef MC_INJECT_B2
   if(v)v^=1;
#endif
   if(!v)w->result.misses++;else{w->result.hits++;if(v!=(k?0x2222:0x1111)){witness(w,2,k?0x2222:0x1111,v,k?b:a);w->result.bad++;}}
  }
  w->result.iterations++;
 }
}
static void b3(Worker*w){
 State*s=w->s;unsigned char *label=s->labels+(s->phase==5?4:0);uint64_t polls=0;
 for(uint32_t k=1;keep(w,&polls);k++){
  if(w->role==0){
   while(__atomic_load_n(&s->ack[0],__ATOMIC_ACQUIRE)!=k-1 || __atomic_load_n(&s->ack[1],__ATOMIC_ACQUIRE)!=k-1)if(!keep(w,&polls))return;
   __atomic_store_n(&s->payload,UINT64_C(0x1234000000000000)^k,__ATOMIC_RELAXED);
   if(s->phase==4)label_store64_release(label,(uint64_t)k|((uint64_t)(uint32_t)~k<<32));
   else {__atomic_store_n((uint32_t*)(label+4),~k,__ATOMIC_RELAXED);__atomic_store_n((uint32_t*)label,k,__ATOMIC_RELEASE);}
  }else{
   uint32_t expected=w->role==1?k:~k;unsigned offset=w->role==1?0:4;
   while(label_load32_acquire(label+offset)!=expected)if(!keep(w,&polls))return;
   /* Split high is NOT a publication flag. Acquire low before testing MP. */
   if(s->phase==5 && w->role==2)while(label_load32_acquire(label)!=k)if(!keep(w,&polls))return;
   uint32_t lo=label_load32_acquire(label),hi=label_load32_acquire(label+4);
   if(lo!=k || hi!=(uint32_t)~k){witness(w,3,(uint64_t)k|((uint64_t)(uint32_t)~k<<32),(uint64_t)lo|((uint64_t)hi<<32),k);w->result.bad++;}
   uint64_t data=__atomic_load_n(&s->payload,__ATOMIC_RELAXED);
   if(data!=(UINT64_C(0x1234000000000000)^k)){witness(w,4,UINT64_C(0x1234000000000000)^k,data,k);w->result.mp_bad++;}
   __atomic_store_n(&s->ack[w->role-1],k,__ATOMIC_RELEASE);
  }
  w->result.iterations=k;
 }
}
static void scheduler(Worker*w){
 /* No SVCs, blocking, yields or shared RMW in the interval; p_ticks is a leaf MRS on Switch. */
 uint64_t n=0;while(!atomic_load_explicit(&w->s->stop,memory_order_relaxed)){
  uint64_t now=p_ticks();if(now>=w->s->deadline)break;n+=4096;
  for(unsigned i=0;i<4096;i++)__asm__ volatile("":::"memory");
 }
 w->result.iterations=n;
}
#else
#include "pending_engine.inc"
#endif
static void worker(void *opaque){
 Worker*w=opaque;State*s=w->s;MCWorkerResult*r=&w->result;
 r->svc_rc=p_self(&r->core,&r->priority,&r->mask);
 int expected=s->phase==6?cores[0]:(s->phase==CACHE_PHASE?cores[w->role&1]:(w->role==0?cores[0]:cores[1]));
 if(r->svc_rc || r->core!=expected || r->mask!=(1ull<<expected) || r->priority!=s->requested_priority)fault(s,-20);
 atomic_fetch_add(&s->ready,1);
 while(!atomic_load_explicit(&s->start,memory_order_acquire) && !atomic_load(&s->stop))p_sleep(100000);
 r->first=p_ticks();
 if(!atomic_load(&s->stop) && r->first<s->deadline){
#ifdef MC_T38_PENDING
 pending(w);
#else
 if(s->phase<3)b1(w);else if(s->phase==3)b2(w);else if(s->phase<6)b3(w);else scheduler(w);
#endif
 }
 r->last=p_ticks();
 r->final_svc_rc=p_self(&r->final_core,&r->final_priority,&r->final_mask);
 if(r->final_svc_rc || r->final_core!=r->core || r->final_priority!=r->priority || r->final_mask!=r->mask)fault(s,-21);
 atomic_fetch_add_explicit(&s->done,1,memory_order_release);
}
int mc_init(uint64_t *mask,int selected[2]){int rc=p_init(mask,cores);initialized=!rc && cores[0]>=0 && cores[1]>=0 && cores[0]!=cores[1];if(!rc && !initialized)rc=-5;selected[0]=cores[0];selected[1]=cores[1];return rc;}
uint64_t mc_duration_ns(int phase){
#ifdef MC_T38_PENDING
 (void)phase;return 2000000000ULL;
#else
 return phase<3?3000000000ULL:phase==3?2000000000ULL:phase<6?1500000000ULL:1000000000ULL;
#endif
}
int mc_run(int phase,uint64_t ns,MCResult*out,int(*poll)(void*),void*arg){
 memset(out,0,sizeof(*out));if(phase<0||phase>=MC_PHASES)return out->error=-1;out->name=names[phase];if(!initialized)return out->error=-5;out->frequency=p_frequency();if(!out->frequency || !ns || ns>4000000000ULL)return out->error=-4;
 State*s=aligned_alloc(128,sizeof(*s));if(!s)return out->error=-2;memset(s,0,sizeof(*s));
 atomic_init(&s->ready,0);atomic_init(&s->done,0);atomic_init(&s->start,0);atomic_init(&s->stop,0);atomic_init(&s->error,0);
 s->phase=phase;s->n=phase==CACHE_PHASE?4:
#ifdef MC_T38_PENDING
 2;
#else
 phase==4||phase==5?3:2;
#endif
 s->frequency=out->frequency;s->requested_priority=phase==6?0x2c:0x3b;out->workers=s->n;
#if defined(__aarch64__)
 if(phase==CACHE_PHASE){memset(recomp_indirect_cache,0,131072);lift_quota_left=0xffffffffu;}
#endif
 #ifdef MC_T38_PENDING
 if(phase>=3)t38_b3_reset();
 int setup=pending_setup(phase);if(setup){free(s);return out->error=setup;}
#endif
 int made=0,started=0;
 for(int i=0;i<s->n;i++){
  Worker*w=&s->workers[i];w->s=s;w->role=i;w->result.core=w->result.priority=w->result.final_core=w->result.final_priority=-1;
  int core=phase==6?cores[0]:phase==CACHE_PHASE?cores[i&1]:i==0?cores[0]:cores[1];
  int rc=p_spawn(&w->thread,worker,w,core,s->requested_priority);if(rc){fault(s,rc);break;}made++;
 }
 if(!atomic_load(&s->error))for(int i=0;i<s->n;i++){int rc=p_start(&s->workers[i].thread);if(rc){fault(s,rc);break;}started++;}
 uint64_t ready_until=p_ticks()+s->frequency;
 while(!atomic_load(&s->error) && atomic_load(&s->ready)!=(unsigned)started){
  if(p_ticks()>=ready_until){fault(s,-3);break;}if(poll && poll(arg)){out->cancelled=1;atomic_store(&s->stop,1);break;}p_sleep(1000000);
 }
 out->start=p_ticks();s->deadline=out->start+(ns/1000)*(s->frequency/1000)/1000; /* ns * Hz / 1e9, bounded input */
 atomic_store_explicit(&s->start,1,memory_order_release);
 while(atomic_load_explicit(&s->done,memory_order_acquire)!=(unsigned)started){
  if(p_ticks()>=s->deadline)atomic_store(&s->stop,1);
  if(poll && poll(arg)){out->cancelled=1;atomic_store(&s->stop,1);}p_sleep(1000000);
 }
 for(int i=0;i<started;i++)if(p_join(&s->workers[i].thread)){out->error=-90;return out->error;} /* retain heap state on failed join */
 for(int i=0;i<made;i++)if(p_close(&s->workers[i].thread)){out->error=-91;return out->error;}
 out->end=p_ticks();out->error=atomic_load(&s->error);
 for(int i=0;i<s->n;i++)out->w[i]=s->workers[i].result;
 out->preemption=phase==6 && out->w[0].iterations && out->w[1].iterations;
 #ifdef MC_T38_PENDING
 out->goal_reached=0;
 if(phase>=3 && t38_b3_bad())out->error=-31;
#else
 out->goal_reached=phase<3 && out->w[0].iterations>=MC_TARGET && out->w[1].samples>=MC_TARGET;
#endif
 free(s);return out->error;
}
