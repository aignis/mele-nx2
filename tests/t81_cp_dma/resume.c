#include <errno.h>
#include "lift_generation_pause.h"
#include <assert.h>
#include <pthread.h>
#include <stdatomic.h>
#include <sched.h>
#include <stdio.h>
#include <string.h>
static atomic_int ready,second,copy,done,stop,resumed,pings;
static atomic_ullong generation;
static unsigned char bytes[64];static uint64_t flight;
static void *guest(void*p){(void)p;lift_pause_guest_begin(7);ready=1;while(!stop){lift_pause_runtime_poll();sched_yield();}bytes[63]=0xa5;resumed=1;lift_pause_guest_end();return 0;}
static void *cp(void*p){(void)p;while(!second)sched_yield();uint64_t h=lift_pause_writer_register(9,"CP second DMA pending");
 while(!lift_pause_writer_try_enter(h)){++pings;if(copy){assert(lift_pause_copy_begin(generation));memset(bytes,0x3c,64);lift_pause_copy_end(generation);copy=0;done=1;}sched_yield();}
 lift_pause_writer_leave(h);lift_pause_writer_unregister(h);return 0;}
static void *retire(void*p){(void)p;lift_pause_writer_leave(flight);lift_pause_writer_unregister(flight);return 0;}
int main(){pthread_t a,b,c;assert(!pthread_create(&a,0,guest,0));while(!ready)sched_yield();flight=lift_pause_writer_register(8,"CP DMA in flight");assert(lift_pause_writer_try_enter(flight));uint64_t g=lift_pause_request();generation=g;LiftPauseReport r;assert(lift_pause_wait(g,1000000,&r)==ETIMEDOUT&&r.first_owner==8);second=1;assert(!pthread_create(&b,0,cp,0));while(pings<5)sched_yield();assert(!pthread_create(&c,0,retire,0));assert(!pthread_join(c,0));assert(!lift_pause_wait(g,1000000000,&r));copy=1;while(!done)sched_yield();assert(!lift_pause_resume(g,&r));stop=1;assert(!pthread_join(a,0)&&!pthread_join(b,0)&&resumed);for(unsigned i=0;i<63;i++)assert(bytes[i]==0x3c);assert(bytes[63]==0xa5);lift_pause_snapshot(&r);assert(!r.registered&&!r.generation);printf("T81_RESUME bytes=64 retired-on-other-thread=1 internal-progress=%d guest-resumed=1 next-DMA-resumed=1 PASS\n",pings);}
