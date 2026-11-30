#include "switch.h"
#include "lift_terminal_runtime.h"
#include "lift_abort_context.h"
#include <unistd.h>
#include <stdlib.h>
#include <stdio.h>
#include <fcntl.h>
#include <errno.h>
#include <string.h>
#include <signal.h>
#include <assert.h>
#include <time.h>
static _Thread_local int slot=-1;static _Thread_local unsigned injected;
static int emergency=-1;static unsigned inject_reentry,inject_short,inject_eintr;
extern void __libnx_exception_handler(ThreadExceptionDump*);
extern void lift_terminal_fast_enter(uint64_t,uint64_t,uint64_t);extern void lift_terminal_fast_leave(uint64_t);
int lift_diag_enabled(void){return 0;}int me1_current_slot(void){return slot;}
uint64_t me1_terminal_generation(void){return slot>=0?(uint64_t)slot+100:0;}
size_t lift_terminal_gpu_snapshot(char *p,size_t n){const char *s="gpu_cpu_cached=1 result=-2 source=mock";size_t k=strlen(s);if(k>=n)k=n?n-1:0;if(k)memcpy(p,s,k);if(n)p[k]=0;return k;}
ssize_t lift_terminal_test_write(int fd,const void *p,size_t n){
 if(inject_reentry && !injected){injected=1;lift_terminal_record("recursive",NULL,0);}
 if(__atomic_exchange_n(&inject_eintr,0,__ATOMIC_RELAXED)){errno=EINTR;return -1;}
 if(__atomic_exchange_n(&inject_short,0,__ATOMIC_RELAXED)){errno=ENOSPC;return 0;}
 return write(fd,p,n);
}
int lift_terminal_test_fsync(int fd){return fsync(fd);}
u64 armGetSystemTick(void){struct timespec t;clock_gettime(CLOCK_MONOTONIC,&t);return (u64)t.tv_sec*1000000000ull+t.tv_nsec;}
u64 armTicksToNs(u64 t){return t;}
Result svcGetInfo(u64 *p,u32 type,u32 h,u64 sub){(void)h;(void)sub;*p=type==4?0x10000000:type==5?0x20000000:type==6?9596567552ull:9592537088ull;return 0;}
Result svcGetThreadId(u64*p,u32 h){(void)h;*p=(uintptr_t)pthread_self();return 0;}
Result svcOutputDebugString(const char*p,u64 n){(void)p;(void)n;return 0;}
Result svcQueryMemory(MemoryInfo*p,u32*i,u64 a){(void)a;p->addr=0x1000;p->size=0x100000;*i=0;return 0;}
void svcExitProcess(void){_exit(86);}void svcSleepThread(s64 ns){struct timespec t={ns/1000000000ll,ns%1000000000ll};nanosleep(&t,NULL);}
u32 svcGetCurrentProcessorNumber(void){return 1;}

Thread *threadGetSelf(void){static _Thread_local Thread t;t.handle=17;return &t;}
Result threadCreate(Thread*t,void(*fn)(void*),void*a,void*s,size_t z,int p,int c){(void)s;(void)z;(void)p;(void)c;t->entry=fn;t->arg=a;return 0;}
static void *entry(void*p){Thread*t=p;t->entry(t->arg);return NULL;}
Result threadStart(Thread*t){return pthread_create(&t->tid,NULL,entry,t);}
Result threadWaitForExit(Thread*t){return pthread_join(t->tid,NULL);}Result threadClose(Thread*t){(void)t;return 0;}
int lift_session_emergency_fd(void){return emergency;}const char *lift_session_build(void){return "base122-test124";}const char *lift_session_run(void){return "fixture";}
int lift_session_failure(const char*a,const char*b,int64_t c,uint64_t d,int32_t e,uint32_t f){(void)a;(void)b;(void)c;(void)d;(void)e;(void)f;const char *s="EXISTING_CAPTURE preserved\n";return write(emergency,s,strlen(s))>0;}
void lift_abnormal_exit_capture(void){lift_terminal_record("existing_abnormal_capture",NULL,0);}
int lift_session_path(char *p,size_t n,const char*s){if(strlen(s)>=n)return 0;strcpy(p,s);return 1;}
static void *writer(void *arg){slot=(int)(uintptr_t)arg;uint64_t a[38]={0};unsigned char g[256]={0};a[7]=64;uint64_t ret=0xabc000+slot;memcpy(g+64,&ret,8);
 for(unsigned i=0;i<150;i++){lift_terminal_hle_enter("sceSaveDataCommit",0x123+slot,a,g,sizeof(g));lift_terminal_hle_leave("sceSaveDataCommit",0x123+slot,a,(uint64_t)slot,g,sizeof(g));}
 lift_terminal_values("worker_return",slot,ret,0,0);return NULL;}
int main(int argc,char **argv){assert(argc==3);char old[1024];snprintf(old,sizeof old,"%s.old",argv[1]);emergency=open(old,O_WRONLY|O_CREAT|O_TRUNC,0600);assert(emergency>=0);assert(lift_terminal_init(argv[1],"base122-test124","fixture"));assert(!lift_diag_enabled());
 const char *mode=argv[2];slot=3;
 if(!strcmp(mode,"exit"))exit(43);if(!strcmp(mode,"_exit"))_exit(44);if(!strcmp(mode,"abort"))abort();
 if(!strcmp(mode,"cpu")){ThreadExceptionDump dump={0};dump.pc.x=0x1234;dump.lr.x=0x5678;dump.far.x=0x9abc;dump.esr=0xdef;dump.error_desc=0x101;__libnx_exception_handler(&dump);}
 if(!strcmp(mode,"break")){assert(svcBreak(8,9,10)==7);return 0;}
 assert(lift_terminal_start_heartbeat());unsigned char g[256]={0};uint64_t a[38]={0};a[7]=128;uint64_t ret=0xf00baa;memcpy(g+128,&ret,8);
 errno=E2BIG;lift_terminal_hle_enter("ordinary_call",1,a,g,sizeof g);lift_terminal_hle_leave("ordinary_call",1,a,7,g,sizeof g);assert(errno==E2BIG);
 lift_terminal_hle_enter("sceSaveDataMount2",0x111,a,g,sizeof g);lift_terminal_hle_leave("sceSaveDataMount2",0x111,a,0x809f0008,g,sizeof g);
 a[5]=16;strcpy((char*)g+16,"/savedata0/auto.sav");lift_terminal_hle_enter("sceKernelOpen",0x222,a,g,sizeof g);lift_terminal_hle_leave("sceKernelOpen",0x222,a,(uint64_t)-1,g,sizeof g);
 lift_terminal_fast_enter(0x333,0x444,0x555);lift_terminal_fast_leave(0x666);lift_terminal_record("fast_metadata",NULL,0);
 pthread_t threads[4];for(uintptr_t i=0;i<4;i++)assert(!pthread_create(&threads[i],NULL,writer,(void*)(i+4)));for(int i=0;i<4;i++)pthread_join(threads[i],NULL);
 inject_reentry=1;lift_terminal_record("outer",NULL,0);inject_reentry=0;inject_eintr=1;lift_terminal_record("eintr_retry",NULL,0);inject_short=1;lift_terminal_record("short_write",NULL,0);lift_terminal_record("post_short",NULL,0);
 char payload[1600];memset(payload,'X',sizeof payload);for(unsigned i=0;i<400;i++)lift_terminal_record("bulk",payload,sizeof payload);
 lift_terminal_record("PROFILE_TRUNCATED_fixture",NULL,0);lift_terminal_stderr("fatal selected",14);lift_terminal_stderr("ordinary noise",14);
 svcSleepThread(2100000000ll);lift_terminal_record("after_truncation",NULL,0);lift_terminal_stop_heartbeat();lift_terminal_record("main_return",NULL,0);return 0;
}

const char *lift_session_directory(void){return "";}
struct _reent;int __real__open_r(struct _reent *r,const char *p,int f,int m){(void)r;return open(p,f,m);}
