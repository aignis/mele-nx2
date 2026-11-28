/* Same collector as diagnostic ELF; fixed-work controls only. */
#define _GNU_SOURCE
#define SAMPLE_CONTROL
#include <pthread.h>
#include <string.h>
#include <stdatomic.h>
#include <inttypes.h>
int me1_current_slot(void){return -1;}
#include "collector.h"
static _Atomic int worker_done;
static volatile uint64_t sink;
static uint64_t fixed_work(uint64_t n) {
    uint64_t x=UINT64_C(0x123456789abcdef);
    for(uint64_t i=0;i<n;++i) {x^=x<<13;x^=x>>7;x^=x<<17;}
    sink=x;return x;
}
static void *worker(void *arg) {
    (void)arg;struct timespec a,b;
    clock_gettime(CLOCK_THREAD_CPUTIME_ID,&a);
    do {fixed_work(1000000);clock_gettime(CLOCK_THREAD_CPUTIME_ID,&b);}
    while(sample_ns(b)-sample_ns(a)<2000000000ULL);
    atomic_store(&worker_done,1);return 0;
}
int main(int argc,char **argv) {
    if(argc<2)return 2;
    int enabled=getenv("ME1_SAMPLE_FILE")!=NULL;
    host_enable_samples();
    struct timespec ca,cb,wa,wb;
    uint64_t checksum=0,n=argc>2?strtoull(argv[2],0,0):UINT64_C(4000000000);
    pthread_t t;
    /* Setup outside the measurement; worker starts only after local arm. */
    clock_gettime(CLOCK_THREAD_CPUTIME_ID,&ca);clock_gettime(CLOCK_MONOTONIC,&wa);
    host_sample_arm();
    if(!strcmp(argv[1],"sleep")) {
        struct timespec delay={2,0};while(nanosleep(&delay,&delay)&&errno==EINTR){}
    } else if(!strcmp(argv[1],"worker")) {
        if(pthread_create(&t,0,worker,0))return 2;
        if(pthread_join(t,0))return 2;
        if(!atomic_load(&worker_done))return 2;
    } else if(!strcmp(argv[1],"fixed") || !strcmp(argv[1],"blocked")) {
        sigset_t prior;int blocked=!strcmp(argv[1],"blocked");
        if(blocked && sigprocmask(SIG_BLOCK,&sample_mask,&prior))return 4;
        errno=EDOM;checksum=fixed_work(n);if(errno!=EDOM)return 3;
        if(blocked && sigprocmask(SIG_SETMASK,&prior,0))return 4;
    }
    else return 2;
    host_sample_disarm();
    clock_gettime(CLOCK_THREAD_CPUTIME_ID,&cb);clock_gettime(CLOCK_MONOTONIC,&wb);
    printf("{\"mode\":\"%s\",\"enabled\":%d,\"iterations\":%"PRIu64",\"checksum\":%"PRIu64",\"cpu_ns\":%"PRIu64",\"wall_ns\":%"PRIu64",\"tid\":%ld}\n",argv[1],enabled,n,checksum,sample_ns(cb)-sample_ns(ca),sample_ns(wb)-sample_ns(wa),(long)syscall(SYS_gettid));
    return 0;
}
