#include "capture.h"
#include "guest_context.h"
#include <switch.h>
#include <stdatomic.h>
#include <assert.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>
static _Atomic uint64_t clock_ns=100;
static _Atomic unsigned closed;
static unsigned created,mode,writes;static pthread_t guest;
static PcMeta first,last;static Thread*sample_task;
uint64_t armGetSystemTick(void){return atomic_load(&clock_ns);}
void svcSleepThread(int64_t ns){atomic_fetch_add(&clock_ns,(uint64_t)ns);usleep(100);}
static void*entry(void*p){Thread*t=p;t->fn(t->arg);return 0;}
Result threadCreate(Thread*t,void(*fn)(void*),void*arg,void*stack,unsigned size,int prio,int core){(void)stack;(void)size;(void)prio;(void)core;created++;if(created==1)sample_task=t;t->fn=fn;t->arg=arg;return mode==4?1:0;}
Result threadStart(Thread*t){return pthread_create(&t->id,0,entry,t);}
void threadWaitForExit(Thread*t){pthread_join(t->id,0);}
void threadClose(Thread*t){(void)t;}
int lift_pf_open(void){return 1;}
int lift_pf_write(const void*p,size_t n,void*ctx){
 (void)ctx;assert(!pthread_equal(pthread_self(),guest));assert(!pthread_equal(pthread_self(),sample_task->id));
 if(n==sizeof(PcMeta)){if(!writes)memcpy(&first,p,n);else memcpy(&last,p,n);}
 writes++;return mode!=3;
}
void lift_pf_close(int complete){if(mode==1)assert(complete);else assert(!complete);atomic_store(&closed,1);}
int main(int argc,char**argv){
 mode=argc>1?atoi(argv[1]):0;guest=pthread_self();pf_switch_init();
#ifdef TEST_OFF
 assert(created==0);pf_switch_principal();pf_switch_stop();assert(!writes);puts("PASS adapter default OFF no tasks or output");return 0;
#endif
 if(mode==4){assert(atomic_load(&closed));pf_switch_stop();puts("PASS adapter task creation failure");return 0;}
 pf_switch_principal();pf_event(PF_ROOT,0,0);pf_event(PF_ENTER,0x123,0x1000);
 if(mode==2){usleep(20000);pf_switch_failure();}
 for(unsigned i=0;i<20000&&!atomic_load(&closed);i++)usleep(100);
 assert(atomic_load(&closed));pf_switch_stop();
 if(mode!=3){assert(first.hz==100&&first.depth==512&&first.capacity==8192&&first.owner);
 assert(first.start_ns-first.guest_ns==30*PF_SECOND&&first.duration_ns==30*PF_SECOND);
 if(mode==1)assert(last.state==PC_COMPLETE&&last.ticks>0);else assert(last.state==PC_PARTIAL&&last.reason==PC_FATAL);}
 puts("PASS integrated adapter separate writer/sampler, principal, delayed window and failure lifecycle");
}
