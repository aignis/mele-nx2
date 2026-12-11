#include "lift_sync.h"
#include <assert.h>
#include <stdatomic.h>
#include <pthread.h>
static _Atomic unsigned rows;
static LiftRtEvent events[65536];
#if LIFT_RUNTIME_TRACE
int lift_rt_active(void){return 1;}
void lift_rt_emit(uint64_t k,uint64_t i,uint64_t g,uint64_t o,uint64_t v){unsigned n=atomic_fetch_add(&rows,1);assert(n<65536);events[n]=(LiftRtEvent){.kind=k,.id=i,.generation=g,.object=o,.value=v};}
#endif
static LiftMutex mutex=LIFT_MUTEX_INITIALIZER(1);
static unsigned count;
static void *worker(void *p){(void)p;lift_rt_native_register(99);for(unsigned n=0;n<1000;n++){lift_mutex_lock(&mutex);++count;lift_mutex_unlock(&mutex);}return 0;}
int main(void){
#if LIFT_RUNTIME_TRACE
 LiftMutex m;LiftCond c;assert(!lift_mutex_init(&m,1));assert(!lift_cond_init(&c));uint64_t gen=LIFT_RT_GEN(&c);assert(gen);
 lift_mutex_lock(&m);assert(lift_cond_wait_ns(&c,&m,1000000)==ETIMEDOUT);lift_cond_signal(&c);lift_cond_broadcast(&c);lift_mutex_unlock(&m);
 assert(!lift_cond_destroy(&c));assert(!lift_cond_init(&c));assert(LIFT_RT_GEN(&c)!=gen);assert(!lift_cond_destroy(&c));assert(!lift_mutex_destroy(&m));
 uint64_t first=lift_rt_native_created(0x9001,7001,0x1234);assert(first);
 lift_rt_native_before_close(0x9001);lift_rt_native_after_close(0x9001,EINVAL);
 lift_rt_native_after_close(0x9001,0);
 uint64_t second=lift_rt_native_created(0x9001,7002,0x2345);assert(second>first);
 lift_rt_native_snapshot();
 unsigned retired=0;for(unsigned i=0;i<atomic_load(&rows);i++)if(events[i].kind==LIFT_RT_NATIVE_RETIRED && events[i].object==0x9001){assert(events[i].id==7001 && events[i].generation==first);++retired;}
 assert(retired==2); /* Successful close event and explicit retired inventory row. */
 pthread_t t[4];for(unsigned i=0;i<4;i++)assert(!pthread_create(&t[i],0,worker,0));for(unsigned i=0;i<4;i++)assert(!pthread_join(t[i],0));assert(count==4000);
 unsigned begins=0,ends=0,timeouts=0,signals=0;uint64_t seen[65536]={0};
 for(unsigned i=0;i<atomic_load(&rows);i++){LiftRtEvent *e=&events[i];if(e->kind==LIFT_RT_WAIT_BEGIN){assert(e->id<65536 && !seen[e->id]);seen[e->id]=1;++begins;}if(e->kind==LIFT_RT_WAIT_END){assert(e->id<65536 && seen[e->id]);seen[e->id]=2;++ends;if(e->value==ETIMEDOUT)++timeouts;}if(e->kind==LIFT_RT_SIGNAL)++signals;}
 assert(begins==ends && begins==4002 && timeouts==1 && signals==2);
#else
 lift_mutex_lock(&mutex);lift_mutex_unlock(&mutex);assert(!atomic_load(&rows));
#endif
 return 0;
}
