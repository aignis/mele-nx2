/* Diagnostic only. No stdio, allocation, locks, guest memory reads in handler.
 * A single fixed record is appended via async-signal-safe write; errno preserved.
 * External tgkill targets the T84_ROLE guest slot=-1 TID, never process SIGALRM. */
#include <errno.h>
#include <fcntl.h>
#include <sys/syscall.h>
static int sample_fd=-1;
static volatile sig_atomic_t sample_seq;
static void host_sample(int signum, siginfo_t *info, void *context) {
    (void)signum; (void)info;
    int saved=errno;
    ucontext_t *uc=context;
    struct { uint64_t seq,tid,slot,pc,x19,x26,x27,x28; } r;
    r.seq=++sample_seq; r.tid=syscall(SYS_gettid);
    r.slot=(uint64_t)(int64_t)me1_current_slot(); r.pc=uc->uc_mcontext.pc;
    r.x19=uc->uc_mcontext.regs[19];r.x26=uc->uc_mcontext.regs[26];
    r.x27=uc->uc_mcontext.regs[27];r.x28=uc->uc_mcontext.regs[28];
    ssize_t n=write(sample_fd,&r,sizeof(r)); (void)n;
    errno=saved;
}
static void host_enable_samples(void) {
    const char *path=getenv("ME1_SAMPLE_FILE");
    if(!path || !*path)return;
    sample_fd=open(path,O_WRONLY|O_CREAT|O_EXCL,0600);
    if(sample_fd<0)abort();
    struct sigaction a={0};a.sa_sigaction=host_sample;
    a.sa_flags=SA_SIGINFO|SA_RESTART;sigemptyset(&a.sa_mask);
    if(sigaction(SIGALRM,&a,0))abort();
    printf("HOST_SAMPLING directed=1 record_bytes=64 anchor=%p\n",(void*)host_sample);
}
