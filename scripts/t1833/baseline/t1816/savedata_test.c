#include <assert.h>
#include <stdint.h>
#include <pthread.h>
#include <string.h>
#include <stdlib.h>
#include <stdatomic.h>
#include <unistd.h>
#include <sys/wait.h>
#include <sys/resource.h>
#include <signal.h>
#include <stdio.h>
#include <sched.h>
extern int lift_savedata_hle(const char*,const uint64_t*,uint8_t*,uint64_t,uint64_t*);
static atomic_uint tries,held,unlocked,contention,release_first;
int __real_pthread_mutex_lock(pthread_mutex_t*);
int __real_pthread_mutex_unlock(pthread_mutex_t*);
int __wrap_pthread_mutex_lock(pthread_mutex_t*m){unsigned t=atomic_fetch_add(&tries,1);int r=__real_pthread_mutex_lock(m);atomic_fetch_add(&held,1);if(atomic_load(&contention) && t==0)while(!atomic_load(&release_first))sched_yield();return r;}
int __wrap_pthread_mutex_unlock(pthread_mutex_t*m){atomic_fetch_add(&unlocked,1);return __real_pthread_mutex_unlock(m);}
static void decline(void){uint64_t a[8]={1,2,3,4,5,6,7,8},before[8];uint8_t g[32],copy[32];memset(g,0x55,32);memcpy(copy,g,32);memcpy(before,a,sizeof a);uint64_t r=0xdeadbeef;assert(!lift_savedata_hle("memcmp",a,g,0,&r));assert(r==0xdeadbeef && !memcmp(g,copy,32) && !memcmp(a,before,sizeof a));}
static void*worker(void*a){(void)a;decline();return 0;}
int main(void){struct rlimit zero={0};setrlimit(RLIMIT_CORE,&zero);alarm(45);decline();assert(tries==1 && held==1 && unlocked==1);
 uint64_t a[8]={0},r=7;uint8_t g[8]={0};assert(!lift_savedata_hle(0,a,g,8,&r));assert(!lift_savedata_hle("memcmp",0,g,8,&r));assert(!lift_savedata_hle("memcmp",a,0,8,&r));assert(!lift_savedata_hle("memcmp",a,g,8,0));assert(tries==1 && r==7);
 atomic_store(&tries,0);atomic_store(&held,0);atomic_store(&unlocked,0);atomic_store(&contention,1);pthread_t one,two;assert(!pthread_create(&one,0,worker,0));while(held!=1)sched_yield();assert(!pthread_create(&two,0,worker,0));while(tries!=2)sched_yield();assert(held==1 && unlocked==0);atomic_store(&release_first,1);assert(!pthread_join(one,0));assert(!pthread_join(two,0));assert(held==2 && unlocked==2);atomic_store(&contention,0);
 const char*names[]={"sceSaveDataDialogInitialize","sceSaveDataMount","sceKernelStat","sceKernelOpen","sceKernelRead","sceKernelWrite","sceKernelClose","sceKernelLseek","sceKernelFsync"};
 for(unsigned i=0;i<9;i++){pid_t p=fork();assert(p>=0);if(!p){lift_savedata_hle(names[i],a,g,8,&r);_exit(0);}int status;assert(waitpid(p,&status,0)==p);assert(WIFSIGNALED(status) && WTERMSIG(status)==SIGABRT);}
 puts("SAVEDATA_DOMAIN_PASS canary/nulls/size0/real_mutex_contention/recognized9trap");return 0;}
