/* Test-only protocol fixture: no game/runtime or NRO change. */
#define _GNU_SOURCE
#include <pthread.h>
#include <stdatomic.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
#include <unistd.h>
#include <sys/syscall.h>
#include <sched.h>
#include <signal.h>
static void stop_signal(int sig) { (void)sig; }
#define WORKERS 32
static pthread_mutex_t wait_mutex=PTHREAD_MUTEX_INITIALIZER;
static pthread_cond_t changed=PTHREAD_COND_INITIALIZER;
static pthread_mutex_t injected_lock=PTHREAD_MUTEX_INITIALIZER;
static _Atomic int ready;
static int stopped;
static uint64_t mono_ns(void) { struct timespec t; clock_gettime(CLOCK_MONOTONIC,&t);return (uint64_t)t.tv_sec*1000000000+t.tv_nsec; }
__attribute__((noinline)) static void worker_wait(unsigned slot) {
 printf("T84_ROLE tid=%ld role=guest slot=%u cpu=%d\n",syscall(SYS_gettid),slot,sched_getcpu());
 pthread_mutex_lock(&wait_mutex);atomic_fetch_add(&ready,1);
 while(!stopped)pthread_cond_wait(&changed,&wait_mutex);
 pthread_mutex_unlock(&wait_mutex);
}
__attribute__((noinline)) static void worker_middle(unsigned slot) { worker_wait(slot); }
__attribute__((noinline)) static void *worker_entry(void *arg) { worker_middle((unsigned)(uintptr_t)arg);return NULL; }
__attribute__((noinline)) static void injected_deadlock(void) {
 puts("T84_INJECTED_HANG kind=nonrecursive_mutex_self_deadlock");fflush(stdout);
 pthread_mutex_lock(&injected_lock);pthread_mutex_lock(&injected_lock);
 abort(); /* Reaching here violates the real blocked-hang control. */
}
int main(int argc,char **argv) {
 signal(SIGINT,stop_signal);setvbuf(stdout,NULL,_IOLBF,0);int hang=(argc==2&&!strcmp(argv[1],"--hang")) || (getenv("T84_HANG_AT") && atoi(getenv("T84_HANG_AT"))>0);pthread_t workers[WORKERS];
 printf("T121_FIXTURE pid=%d workers=%d mode=%s\n",getpid(),WORKERS,hang?"hang":"normal");
 for(unsigned i=0;i<WORKERS;i++)if(pthread_create(&workers[i],NULL,worker_entry,(void*)(uintptr_t)i))return 2;
 while(atomic_load(&ready)!=WORKERS)usleep(1000);
 printf("T121_ALL_THREADS_READY count=%d\n",WORKERS+1);
 printf("E2_PROGRESS mono_ns=%llu blocks=1 flips=1 fast=0\n",(unsigned long long)mono_ns());
 usleep(100000);
 printf("E2_PROGRESS mono_ns=%llu blocks=2 flips=2 fast=0\n",(unsigned long long)mono_ns());
 if(hang)injected_deadlock();
 usleep(2000000);
 printf("E2_IME mono_us=%llu blocks=2 flips=2 fast=0\n",(unsigned long long)(mono_ns()/1000));
 pthread_mutex_lock(&wait_mutex);stopped=1;pthread_cond_broadcast(&changed);pthread_mutex_unlock(&wait_mutex);
 for(unsigned i=0;i<WORKERS;i++)pthread_join(workers[i],NULL);
 puts("T121_NORMAL_EXIT");return 0;
}
