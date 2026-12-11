#define _GNU_SOURCE
#include <errno.h>
#include <pthread.h>
#include <signal.h>
#include <stdint.h>
#include <stdlib.h>
#include <string.h>
#include <sys/syscall.h>
#include <ucontext.h>
#include <unistd.h>
#include <time.h>
#include <stdio.h>
static void platform_fail(int line){char b[80];int n=snprintf(b,sizeof b,"PLATFORM_REJECT line=%d\n",line);write(2,b,n);_exit(90);}
#define abort() platform_fail(__LINE__)

/* Fixture ABI: Horizon opaque sync handles are represented by their guest
 * address. Slots are process-lifetime objects; tests use a bounded set. */
enum { SLOT_COUNT = 256 };
struct sync_slot { uintptr_t key; pthread_mutex_t mutex; pthread_cond_t cond; };
static struct sync_slot slots[SLOT_COUNT];
static pthread_mutex_t slots_guard = PTHREAD_MUTEX_INITIALIZER;
static struct sync_slot *slot_for(const void *p) {
    uintptr_t k=(uintptr_t)p; pthread_mutex_lock(&slots_guard);
    for (unsigned i=0;i<SLOT_COUNT;i++) if (slots[i].key==k) { pthread_mutex_unlock(&slots_guard); return &slots[i]; }
    for (unsigned i=0;i<SLOT_COUNT;i++) if (!slots[i].key) {
        slots[i].key=k; pthread_mutex_init(&slots[i].mutex,0); pthread_cond_init(&slots[i].cond,0);
        pthread_mutex_unlock(&slots_guard); return &slots[i];
    }
    pthread_mutex_unlock(&slots_guard); abort();
}

/* Linux cross sysroot has glibc, not newlib headers. newlib archive members
 * are extracted separately; the fixture routes errno through glibc TLS. */
struct _reent;
struct _reent *__getreent(void) { return (struct _reent *)(void *)__errno_location(); }
uint32_t svcGetThreadId(uint64_t *out,uint32_t handle) { if(handle!=0xffff8000u || !out)abort();*out=(uint64_t)syscall(SYS_gettid);return 0; }
uint64_t me1_fixture_tid(void) { return (uint64_t)syscall(SYS_gettid); }

/* Horizon-shaped wrappers used by the adapted fixture. timeout 0xEA01 is the
 * specified poll timeout and maps to ETIMEDOUT without waiting. */
int fixture_mutex_lock(void *addr) { return pthread_mutex_lock(&slot_for(addr)->mutex); }
int fixture_mutex_unlock(void *addr) { return pthread_mutex_unlock(&slot_for(addr)->mutex); }
int fixture_cond_signal(void *addr) { return pthread_cond_signal(&slot_for(addr)->cond); }
int fixture_cond_wait(void *cond_addr, void *mutex_addr, uint32_t timeout) {
    struct sync_slot *c=slot_for(cond_addr), *m=slot_for(mutex_addr);
    if (timeout==0xEA01) return ETIMEDOUT;
    return pthread_cond_wait(&c->cond,&m->mutex);
}

extern long host_sh_call(unsigned long, unsigned long *);
long nro_sh_call(unsigned long op, unsigned long *block) { return host_sh_call(op,block); }

static void sigill_handler(int sig, siginfo_t *si, void *vp) {
    (void)sig; (void)si;
    ucontext_t *uc=(ucontext_t *)vp;
#if defined(__aarch64__)
    uint32_t insn=*(const uint32_t *)(uintptr_t)uc->uc_mcontext.pc;
    if ((insn & ~31u) != 0xd53be020u) _exit(128+SIGILL);
    unsigned rt=insn & 31u;
    uint64_t ticks;
    __asm__ volatile("mrs %0, cntvct_el0" : "=r"(ticks));
    if (rt!=31) uc->uc_mcontext.regs[rt]=ticks;
    uc->uc_mcontext.pc += 4;
#else
    _exit(128+SIGILL);
#endif
}
__attribute__((constructor)) static void install_sigill_adapter(void) {
    struct sigaction sa; memset(&sa,0,sizeof(sa)); sa.sa_sigaction=sigill_handler;
    sa.sa_flags=SA_SIGINFO; sigemptyset(&sa.sa_mask);
    if (sigaction(SIGILL,&sa,0)) abort();
}

/* Exact Horizon ABI entrypoints used by the retained Switch objects. */
void mutexLock(uint32_t *p){if(fixture_mutex_lock(p))abort();}
void mutexUnlock(uint32_t *p){if(fixture_mutex_unlock(p))abort();}
void svcSignalProcessWideKey(uint32_t *p,int32_t count){
 struct sync_slot*c=slot_for(p);
 if(count==-1 || count==2147483647){if(pthread_cond_broadcast(&c->cond))abort();}
 else if(count>=0 && count<=256){for(int i=0;i<count;i++)if(pthread_cond_signal(&c->cond))abort();}
 else abort();
}
uint32_t condvarWaitTimeout(uint32_t*c,uint32_t*m,uint64_t ns){
 struct sync_slot*cv=slot_for(c),*mu=slot_for(m);int rc;
 if(ns==UINT64_MAX)rc=pthread_cond_wait(&cv->cond,&mu->mutex);
 else {struct timespec t;if(clock_gettime(CLOCK_REALTIME,&t))abort();
 uint64_t sec=ns/1000000000,rem=ns%1000000000;
 if(sec>0x7fffffffu)abort();t.tv_sec+=(time_t)sec;t.tv_nsec+=(long)rem;
 if(t.tv_nsec>=1000000000){t.tv_sec++;t.tv_nsec-=1000000000;}
 rc=pthread_cond_timedwait(&cv->cond,&mu->mutex,&t);}
 if(rc==ETIMEDOUT)return 0xEA01;if(rc)abort();return 0;
}
static void reject_audio(const char*n){if(n && (!strncmp(n,"sceAudio",8)||!strncmp(n,"sceAjm",6)||!strncmp(n,"sceNgs",6)))abort();}
unsigned lift_audio_import_index(const char*n){reject_audio(n);return 0;}
unsigned lift_audio_timing_op(const char*n){reject_audio(n);return 0;}
void lift_audio_import_record(unsigned i,uint64_t r){(void)i;(void)r;abort();}
void lift_audio_timing_dispatch_begin(void*p,unsigned port,unsigned op,uint64_t site){(void)p;(void)port;(void)op;(void)site;abort();}
void lift_audio_timing_dispatch_end(void*p){(void)p;abort();}
void lift_audio_diag_lifecycle(const char*n,uint64_t site,const uint64_t*a,uint64_t r){(void)n;(void)site;(void)a;(void)r;abort();}
int lift_diag_enabled(void){return 0;}
void lift_overlay_present(uint64_t ns){(void)ns;abort();}
