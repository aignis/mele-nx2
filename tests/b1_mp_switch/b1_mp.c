/* SPDX-License-Identifier: MIT */
#include "b1_mp.h"
#include <switch.h>
#include <stdatomic.h>
#include <stddef.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>

#define B1_MAX_NS UINT64_C(600000000000)
#define B1_DEFAULT_ITERATIONS UINT64_C(1000000000)
typedef struct {
    _Alignas(128) uint64_t data;
    _Alignas(128) uint64_t flag;
    _Alignas(128) uint64_t ack;
} B1Cell;
_Static_assert(offsetof(B1Cell,flag)==128 && offsetof(B1Cell,ack)==256,"assembly offsets");
_Static_assert(__atomic_always_lock_free(8,0) && __atomic_always_lock_free(4,0),"lock-free protocol");
typedef struct {uint64_t flag,data;} Observation;
extern void b1_publish_weak(B1Cell*,uint64_t);
extern void b1_publish_release(B1Cell*,uint64_t);
extern void b1_publish_fenced(B1Cell*,uint64_t);
extern Observation b1_observe_weak(B1Cell*);
extern Observation b1_observe_acquire(B1Cell*);
extern Observation b1_observe_fenced(B1Cell*);
typedef struct State State;
typedef struct {
    State *state;
    Thread thread;
    uint64_t completed,bad,first_bad_iteration,first_bad_data;
    int role,core,observed_start,observed_end;
} Worker;
struct State {
    B1Cell cell;
    _Alignas(128) atomic_uint start,stop;
    atomic_int fault;
    uint64_t iterations,started_ns,timeout_ns;
    int mode;
    Worker workers[2];
};

static uint64_t now_ns(void) {
    struct timespec ts;
    if(clock_gettime(CLOCK_MONOTONIC,&ts)!=0)return 0;
    return (uint64_t)ts.tv_sec*UINT64_C(1000000000)+(uint64_t)ts.tv_nsec;
}
static void fail(State *s,int fault) {
    int expected=0;
    atomic_compare_exchange_strong_explicit(&s->fault,&expected,fault,memory_order_relaxed,memory_order_relaxed);
    atomic_store_explicit(&s->stop,1,memory_order_release);
}
static int check(Worker *w,uint64_t *polls) {
    State *s=w->state;
    if(atomic_load_explicit(&s->stop,memory_order_acquire))return 0;
    if((++*polls&4095)==0) {
        uint64_t now=now_ns();
        if(!now){fail(s,B1_MP_CLOCK_ERROR);return 0;}
        if(now-s->started_ns>=s->timeout_ns){fail(s,B1_MP_TIMEOUT);return 0;}
        w->observed_end=(int)svcGetCurrentProcessorNumber();
        if(w->observed_end!=w->core){fail(s,B1_MP_CORE_ERROR);return 0;}
    }
    return 1;
}
static uint64_t ack_load(const B1Cell *c) {
    uint64_t value;
    __asm__ volatile("ldar %0, [%1]":"=r"(value):"r"(&c->ack):"memory");
    return value;
}
static void ack_store(B1Cell *c,uint64_t value) {
    __asm__ volatile("stlr %0, [%1]"::"r"(value),"r"(&c->ack):"memory");
}
static void entry(void *opaque) {
    Worker *w=opaque;State *s=w->state;uint64_t polls=0;
    w->observed_start=w->observed_end=(int)svcGetCurrentProcessorNumber();
    if(w->observed_start!=w->core){fail(s,B1_MP_CORE_ERROR);return;}
    while(!atomic_load_explicit(&s->start,memory_order_acquire)) {
        if(!check(w,&polls))return;
        /* Controller may still be on this pinned core on Horizon. */
        svcSleepThread(100000);
    }
    void (*publish)(B1Cell*,uint64_t)=s->mode==B1_MP_WEAK?b1_publish_weak:
        s->mode==B1_MP_RELEASE_ACQUIRE?b1_publish_release:b1_publish_fenced;
    Observation (*observe)(B1Cell*)=s->mode==B1_MP_WEAK?b1_observe_weak:
        s->mode==B1_MP_RELEASE_ACQUIRE?b1_observe_acquire:b1_observe_fenced;
    for(uint64_t seq=1;seq<=s->iterations;seq++) {
        if(!check(w,&polls))return;
        if(w->role==0) {
            while(ack_load(&s->cell)!=seq-1)if(!check(w,&polls))return;
            publish(&s->cell,seq);
        } else {
            Observation got;
            do {if(!check(w,&polls))return;got=observe(&s->cell);}while(got.flag!=seq);
            if(got.data!=seq) {
                if(!w->bad){w->first_bad_iteration=seq;w->first_bad_data=got.data;}
                w->bad++;
            }
            ack_store(&s->cell,seq);
        }
        w->completed=seq;
    }
    w->observed_end=(int)svcGetCurrentProcessorNumber();
    if(w->observed_end!=w->core)fail(s,B1_MP_CORE_ERROR);
}
int b1_mp_run(const B1MPConfig *config,B1MPResult *out) {
    if(!config || !out)return B1_MP_INVALID;
    memset(out,0,sizeof(*out));out->mode=config->mode;
    for(int i=0;i<2;i++)out->observed_start[i]=out->observed_end[i]=-1;
    uint64_t iterations=config->iterations?config->iterations:B1_DEFAULT_ITERATIONS;
    uint64_t timeout=config->timeout_ns?config->timeout_ns:B1_MAX_NS;
    if(config->mode<0 || config->mode>2 || iterations==UINT64_MAX || timeout>B1_MAX_NS)
        return out->status=B1_MP_INVALID;
    out->requested_iterations=iterations;
    u64 mask=0;Result rc=svcGetInfo(&mask,InfoType_CoreMask,CUR_PROCESS_HANDLE,0);
    out->svc_result=rc;out->process_mask=mask;
    if(R_FAILED(rc) || mask>UINT32_MAX)return out->status=B1_MP_UNAVAILABLE;
    int cores[2]={config->writer_core,config->reader_core};
    if(cores[0]<0)for(int n=0;n<32;n++)if(mask&(UINT64_C(1)<<n)){cores[0]=n;break;}
    if(cores[1]<0)for(int n=0;n<32;n++)if(n!=cores[0] && (mask&(UINT64_C(1)<<n))){cores[1]=n;break;}
    if(cores[0]<0 || cores[0]>=32 || cores[1]<0 || cores[1]>=32 || cores[0]==cores[1] ||
       !(mask&(UINT64_C(1)<<cores[0])) || !(mask&(UINT64_C(1)<<cores[1])))return out->status=B1_MP_UNAVAILABLE;
    State *s=aligned_alloc(128,sizeof(*s));if(!s)return out->status=B1_MP_THREAD_ERROR;
    memset(s,0,sizeof(*s));atomic_init(&s->start,0);atomic_init(&s->stop,0);atomic_init(&s->fault,0);
    s->iterations=iterations;s->timeout_ns=timeout;s->mode=config->mode;s->started_ns=now_ns();
    if(!s->started_ns){free(s);return out->status=B1_MP_CLOCK_ERROR;}
    for(int i=0;i<2;i++)s->workers[i].observed_start=s->workers[i].observed_end=-1;
    int created=0,started=0,status=B1_MP_OK;
    for(int i=0;i<2;i++) {
        Worker *w=&s->workers[i];w->state=s;w->role=i;w->core=cores[i];w->observed_start=w->observed_end=-1;
        out->requested_cores[i]=cores[i];
        rc=threadCreate(&w->thread,entry,w,NULL,0x10000,0x2c,cores[i]);
        if(R_FAILED(rc)){status=B1_MP_THREAD_ERROR;break;}created++;
        rc=svcSetThreadCoreMask(w->thread.handle,cores[i],1u<<cores[i]);
        if(R_FAILED(rc)){status=B1_MP_CORE_ERROR;break;}
        s32 preferred=-1;u64 actual=0;
        rc=svcGetThreadCoreMask(&preferred,&actual,w->thread.handle);out->thread_masks[i]=actual;
        if(R_FAILED(rc) || actual!=(UINT64_C(1)<<cores[i]) || preferred!=cores[i]){status=B1_MP_CORE_ERROR;break;}
    }
    if(!status)for(int i=0;i<2;i++) {
        rc=threadStart(&s->workers[i].thread);
        if(R_FAILED(rc)){status=B1_MP_THREAD_ERROR;break;}started++;
    }
    if(status){out->svc_result=rc;fail(s,status);}
    else atomic_store_explicit(&s->start,1,memory_order_release);
    for(int i=0;i<started;i++) {
        rc=threadWaitForExit(&s->workers[i].thread);
        if(R_FAILED(rc)) {
            fail(s,B1_MP_JOIN_ERROR);out->svc_result=rc;
            /* State includes Thread structures and worker args: preserve all of it. */
            return out->status=B1_MP_JOIN_ERROR;
        }
    }
    for(int i=0;i<created;i++) {
        rc=threadClose(&s->workers[i].thread);
        if(R_FAILED(rc)){out->svc_result=rc;return out->status=B1_MP_THREAD_ERROR;}
    }
    for(int i=0;i<2;i++){out->observed_start[i]=s->workers[i].observed_start;out->observed_end[i]=s->workers[i].observed_end;}
    out->writer_completed=s->workers[0].completed;out->reader_completed=s->workers[1].completed;
    out->bad=s->workers[1].bad;out->first_bad_iteration=s->workers[1].first_bad_iteration;out->first_bad_data=s->workers[1].first_bad_data;
    uint64_t now=now_ns();out->elapsed_ns=now?now-s->started_ns:0;
    if(!status)status=atomic_load_explicit(&s->fault,memory_order_relaxed);
    if(!status && !now)status=B1_MP_CLOCK_ERROR;
    if(!status && (out->writer_completed!=iterations || out->reader_completed!=iterations))status=B1_MP_THREAD_ERROR;
    if(!status && config->mode!=B1_MP_WEAK && out->bad)status=B1_MP_BAD_ORDER;
    free(s);return out->status=status;
}
