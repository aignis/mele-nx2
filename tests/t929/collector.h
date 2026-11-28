/* Reused from T905 2f72e027 tests/t895_sample/collector.h; end label 150. */
/* Linux/AArch64 bank only. T889 wire layout is unchanged (8 x 64 bits).
 * All setup/reporting is outside the handler. No external signal sender. */
#include <errno.h>
#include <fcntl.h>
#include <limits.h>
#include <signal.h>
#include <stdint.h>
#include <stdatomic.h>
#include <stdio.h>
#include <stdlib.h>
#include <sys/syscall.h>
#include <time.h>
#include <ucontext.h>
#include <unistd.h>
#ifndef SAMPLE_PERIOD_NS
#define SAMPLE_PERIOD_NS 10000000L
#endif
static int sample_fd=-1, sample_meta=-1, sample_created, sample_active;
static timer_t sample_timer;
static int sample_enabled;
static pid_t sample_tid;
static sigset_t sample_mask;
static struct timespec sample_start;
#ifndef SAMPLE_CONTROL
static _Atomic unsigned sample_requests;
static int sample_completed;
struct sample_boundary { long tid; int slot; uint64_t wall_ns; };
static struct sample_boundary sample_boundaries[2];
#endif
static volatile sig_atomic_t sample_seq, sample_lost, sample_errors, sample_foreign, sample_overflow, sample_write_errno;
struct sample_record { uint64_t seq,tid,slot,pc,x19,x26,x27,x28; };
_Static_assert(sizeof(struct sample_record)==64,"T889 record size");
static void sample_add(volatile sig_atomic_t *p, int n) {
    if(n<0 || *p>INT_MAX-n) {sample_overflow=1;return;} *p+=n;
}
static void sample_fail(const char *stage) {
    int e=errno;
    dprintf(sample_meta<0?2:sample_meta,"{\"event\":\"error\",\"stage\":\"%s\",\"errno\":%d,\"tid\":%ld}\n",stage,e,(long)syscall(SYS_gettid));
    _exit(2); /* Unsupported timers are a failed gate, never wall fallback. */
}
static void host_sample(int signum, siginfo_t *info, void *context) {
    int saved=errno;
    if(signum!=SIGALRM || info->si_code!=SI_TIMER ||
       info->si_value.sival_ptr!=&sample_timer || syscall(SYS_gettid)!=sample_tid) {
        sample_add(&sample_foreign,1); errno=saved; return;
    }
    sample_add(&sample_seq,1); sample_add(&sample_lost,info->si_overrun);
    ucontext_t *uc=context;
    struct sample_record r={sample_seq,(uint64_t)sample_tid,
        (uint64_t)(int64_t)me1_current_slot(),uc->uc_mcontext.pc,
        uc->uc_mcontext.regs[19],uc->uc_mcontext.regs[26],
        uc->uc_mcontext.regs[27],uc->uc_mcontext.regs[28]};
    ssize_t written=write(sample_fd,&r,sizeof(r));
    if(written!=(ssize_t)sizeof(r)) {sample_write_errno=written<0?errno:EIO;sample_add(&sample_errors,1);}
    errno=saved;
}
static uint64_t sample_ns(struct timespec t) {
    return (uint64_t)t.tv_sec*1000000000ULL+t.tv_nsec;
}
static void host_enable_samples(void) {
    const char *path=getenv("ME1_SAMPLE_FILE"), *meta=getenv("ME1_SAMPLE_META");
    if(!path || !*path)return;
    if(!meta || !*meta) {errno=EINVAL;sample_fail("metadata_path");}
    sample_meta=open(meta,O_WRONLY|O_CREAT|O_EXCL,0600);
    if(sample_meta<0)sample_fail("metadata_open");
    sample_fd=open(path,O_WRONLY|O_CREAT|O_EXCL,0600);
    if(sample_fd<0)sample_fail("samples_open");
    sample_tid=syscall(SYS_gettid);
    sigemptyset(&sample_mask);sigaddset(&sample_mask,SIGALRM);
    struct sigaction a={0};a.sa_sigaction=host_sample;
    a.sa_flags=SA_SIGINFO|SA_RESTART;sigemptyset(&a.sa_mask);
    if(sigaction(SIGALRM,&a,0))sample_fail("sigaction");
    struct sigevent ev={0};ev.sigev_notify=SIGEV_THREAD_ID;
    ev.sigev_signo=SIGALRM;ev.sigev_value.sival_ptr=&sample_timer;
    ev._sigev_un._tid=sample_tid; /* Linux/glibc ABI. Created by sampled main. */
    if(timer_create(CLOCK_THREAD_CPUTIME_ID,&ev,&sample_timer))sample_fail("timer_create");
    sample_created=1;sample_enabled=1;
    dprintf(sample_meta,"{\"event\":\"created\",\"metric\":\"thread_cpu\",\"clock\":\"CLOCK_THREAD_CPUTIME_ID\",\"notify\":\"SIGEV_THREAD_ID\",\"period_ns\":%ld,\"record_bytes\":64,\"tid\":%ld}\n",SAMPLE_PERIOD_NS,(long)sample_tid);
}
static void sample_owner(void) {
    if(syscall(SYS_gettid)!=sample_tid) {errno=EPERM;sample_fail("wrong_owner");}
}
static void sample_boundary_report(int index) {
#ifndef SAMPLE_CONTROL
    struct timespec now;
    if(clock_gettime(CLOCK_MONOTONIC,&now))sample_fail("boundary_clock");
    struct sample_boundary b=sample_boundaries[index];
    dprintf(sample_meta,"{\"event\":\"boundary_ack\",\"flip\":%d,\"request_tid\":%ld,\"request_slot\":%d,\"request_wall_ns\":%llu,\"ack_tid\":%ld,\"ack_slot\":%d,\"ack_wall_ns\":%llu}\n",index?150:30,b.tid,b.slot,(unsigned long long)b.wall_ns,(long)syscall(SYS_gettid),me1_current_slot(),(unsigned long long)sample_ns(now));
#else
    (void)index;
#endif
}
static void host_sample_arm(void) {
    if(!sample_created)return;
    sample_owner();
    if(sample_active) {errno=EBUSY;sample_fail("double_arm");}
    sample_boundary_report(0);
    sigset_t old;
    if(sigprocmask(SIG_BLOCK,&sample_mask,&old))sample_fail("block_arm");
    if(sigismember(&old,SIGALRM)) {errno=EINVAL;sample_fail("signal_already_blocked");}
    struct itimerspec it={{0,SAMPLE_PERIOD_NS},{0,SAMPLE_PERIOD_NS}};
    if(clock_gettime(CLOCK_THREAD_CPUTIME_ID,&sample_start))sample_fail("clock_arm");
    if(timer_settime(sample_timer,0,&it,0))sample_fail("timer_arm");
    sample_active=1;
    if(sigprocmask(SIG_SETMASK,&old,0))sample_fail("unblock_arm");
    dprintf(sample_meta,"{\"event\":\"armed\",\"flip\":30,\"cpu_ns\":%llu}\n",(unsigned long long)sample_ns(sample_start));
}
static void host_sample_disarm(void) {
    if(!sample_created)return;
    sample_owner();
    if(!sample_active) {errno=EINVAL;sample_fail("not_armed");}
    sample_boundary_report(1);
    sigset_t old;
    if(sigprocmask(SIG_BLOCK,&sample_mask,&old))sample_fail("block_disarm");
    struct timespec end,zero={0,0};struct itimerspec it={0};
    if(clock_gettime(CLOCK_THREAD_CPUTIME_ID,&end))sample_fail("clock_disarm");
    if(timer_settime(sample_timer,0,&it,0))sample_fail("timer_disarm");
    /* Drain a queued expiration; don't leak it into later control windows. */
    siginfo_t info;unsigned drained=0,drained_lost=0;
    for(;;) {
        int rc=sigtimedwait(&sample_mask,&info,&zero);
        if(rc<0) {if(errno==EINTR)continue;if(errno==EAGAIN)break;sample_fail("drain");}
        if(info.si_code==SI_TIMER && info.si_value.sival_ptr==&sample_timer) {
            ++drained;drained_lost+=(unsigned)info.si_overrun;
        } else sample_add(&sample_foreign,1);
    }
    sample_active=0;
    if(timer_delete(sample_timer))sample_fail("timer_delete");
    sample_created=0;
    if(sigprocmask(SIG_SETMASK,&old,0))sample_fail("unblock_disarm");
    dprintf(sample_meta,"{\"event\":\"disarmed\",\"flip\":150,\"metric\":\"thread_cpu\",\"period_ns\":%ld,\"tid\":%ld,\"cpu_end_ns\":%llu,\"cpu_delta_ns\":%llu,\"delivered\":%d,\"overruns\":%d,\"drained\":%u,\"drained_overruns\":%u,\"write_errors\":%d,\"write_errno\":%d,\"foreign_signals\":%d,\"counter_overflow\":%d}\n",SAMPLE_PERIOD_NS,(long)sample_tid,(unsigned long long)sample_ns(end),(unsigned long long)(sample_ns(end)-sample_ns(sample_start)),sample_seq,sample_lost,drained,drained_lost,sample_errors,sample_write_errno,sample_foreign,sample_overflow);
    close(sample_fd);close(sample_meta);sample_fd=sample_meta=-1;
}
#ifndef SAMPLE_CONTROL
/* Publisher may be guest slot 15. Never touch the main's timer here. */
extern void __real_t886_flip_marker(uint64_t);
void __wrap_t886_flip_marker(uint64_t f) {
    if(sample_enabled && (f==30 || f==150)) {
        int i=f==150;struct timespec now;
        if(clock_gettime(CLOCK_MONOTONIC,&now))sample_fail("publish_clock");
        sample_boundaries[i]=(struct sample_boundary){syscall(SYS_gettid),me1_current_slot(),sample_ns(now)};
        atomic_fetch_or_explicit(&sample_requests,1u<<i,memory_order_release);
    }
    __real_t886_flip_marker(f);
}
/* Normal HLE checkpoints, outside signal context. Only the sampled main acts. */
void host_sample_checkpoint(void) {
    if(syscall(SYS_gettid)!=sample_tid || me1_current_slot()!=-1 || sample_completed)return;
    unsigned request=atomic_load_explicit(&sample_requests,memory_order_acquire);
    if((request&2) && !sample_active) {errno=ETIMEDOUT;sample_fail("missed_start_boundary");}
    if((request&1) && !sample_active)host_sample_arm();
    if((request&2) && sample_active) {host_sample_disarm();sample_completed=1;}
}
#endif
