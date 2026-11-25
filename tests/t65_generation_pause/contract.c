#define _GNU_SOURCE
#include "lift_generation_pause.h"
#include "lift_sync.h"
#include <stdio.h>
#include <pthread.h>
#include <stdatomic.h>
#include <string.h>
#include <unistd.h>
#include <stdlib.h>
#define CHECK(x)do{if(!(x)){fprintf(stderr,"FAIL %d %s\n",__LINE__,#x);abort();}}while(0)
static atomic_int started,allow,done,new_attempt,new_done,stop;
static unsigned char bytes[64];static LiftMutex service=LIFT_MUTEX_INITIALIZER(LIFT_LOCK_SERVICE);
static void await(atomic_int*p){for(unsigned i=0;i<10000;i++){if(atomic_load(p))return;usleep(100);}CHECK(0);}
static void reset(void){atomic_store(&started,0);atomic_store(&allow,0);atomic_store(&done,0);memset(bytes,0,sizeof bytes);}
static void*active_hle(void*arg){(void)arg;lift_pause_guest_begin(71);LiftPauseFrame f=lift_pause_hle_begin("sceFiosFHReadSync/kernel read active");lift_mutex_lock(&service);memset(bytes,0xa1,32);atomic_store(&started,1);await(&allow);lift_mutex_unlock(&service);lift_pause_runtime_poll();lift_mutex_lock(&service);memset(bytes+32,0xb2,32);lift_mutex_unlock(&service);lift_pause_hle_end(f);lift_pause_guest_end();atomic_store(&done,1);return 0;}
static void*new_writer(void*arg){(void)arg;uint64_t h=lift_pause_writer_register(99,"new writer");atomic_store(&new_attempt,1);lift_pause_writer_enter(h);atomic_store(&new_done,1);lift_pause_writer_leave(h);lift_pause_writer_unregister(h);return 0;}
static void active_test(int cancel){reset();atomic_store(&new_attempt,0);atomic_store(&new_done,0);pthread_t a,b;CHECK(!pthread_create(&a,0,active_hle,0));await(&started);uint64_t g=lift_pause_request();CHECK(g);LiftPauseReport report;
 CHECK(lift_pause_wait(g,1000000,&report)==ETIMEDOUT);CHECK(!report.all_acked&&report.first_owner==71&&strstr(report.first_label,"sceFios"));CHECK(lift_pause_resume(g,0)==EBUSY);CHECK(!lift_pause_copy_begin(g));CHECK(!done);
 lift_pause_snapshot(&report);uint64_t blocked_before=report.blocked_entries;CHECK(!pthread_create(&b,0,new_writer,0));await(&new_attempt);for(unsigned i=0;i<10000;i++){lift_pause_snapshot(&report);if(report.blocked_entries>blocked_before)break;usleep(100);}CHECK(report.blocked_entries>blocked_before&&!new_done);
 if(cancel){CHECK(!lift_pause_cancel(g,&report)&&report.cancelled&&!report.all_acked);atomic_store(&allow,1);}
 else{atomic_store(&allow,1);CHECK(!lift_pause_wait(g,1000000000,&report));CHECK(report.all_acked&&!report.active&&!done&&!new_done);CHECK(lift_mutex_try_lock(&service));lift_mutex_unlock(&service);for(unsigned i=0;i<64;i++)CHECK(bytes[i]==(i<32?0xa1:0xb2));CHECK(!lift_pause_copy_allowed());CHECK(lift_pause_copy_hold(g));CHECK(lift_pause_resume(g,0)==EBUSY);CHECK(lift_pause_wait_retired(g,0,0)==ETIMEDOUT);CHECK(lift_pause_copy_begin(g));CHECK(lift_pause_copy_allowed());CHECK(lift_pause_resume(g,0)==EBUSY&&lift_pause_cancel(g,0)==EBUSY);lift_pause_copy_end(g);CHECK(lift_pause_resume(g,0)==EBUSY);lift_pause_copy_drop(g);CHECK(!lift_pause_wait_retired(g,0,0));CHECK(lift_pause_resume(g+1,0)==EINVAL);CHECK(!lift_pause_resume(g,&report));CHECK(report.all_acked&&!report.cancelled&&report.pause_ns>=report.wait_ns);}
 CHECK(!pthread_join(a,0)&&!pthread_join(b,0));CHECK(done&&new_done);CHECK(!lift_pause_copy_begin(g));printf("ACTIVE_HLE cancel=%d generation=%llu wait_ns=%llu pause_ns=%llu PASS\n",cancel,(unsigned long long)g,(unsigned long long)report.wait_ns,(unsigned long long)report.pause_ns);
}
static atomic_ulong writes;
static void*loop(void*unused){(void)unused;lift_pause_guest_begin(3);atomic_store(&started,1);while(!atomic_load(&stop)){atomic_fetch_add(&writes,1);lift_pause_runtime_poll();}lift_pause_guest_end();return 0;}
static void stress(void){reset();atomic_store(&stop,0);atomic_store(&writes,0);pthread_t t;CHECK(!pthread_create(&t,0,loop,0));await(&started);uint64_t previous=0;
 for(unsigned i=0;i<1000;i++){uint64_t g=lift_pause_request();CHECK(g>previous&&lift_pause_request()==0);LiftPauseReport out;CHECK(!lift_pause_wait(g,1000000000,&out));unsigned long n=atomic_load(&writes);CHECK(out.all_acked&&!out.active);for(unsigned j=0;j<20;j++)CHECK(atomic_load(&writes)==n);CHECK(lift_pause_wait(previous,0,0)==EINVAL);CHECK(!lift_pause_resume(g,&out));previous=g;}
 atomic_store(&stop,1);CHECK(!pthread_join(t,0));printf("GENERATIONS cycles=1000 writes=%lu PASS\n",atomic_load(&writes));
}
static void*idle_hle(void*unused){(void)unused;lift_pause_guest_begin(8);LiftPauseFrame f=lift_pause_hle_begin("HLE waiting for download");unsigned active=lift_pause_idle_begin("HLE wait after last write");atomic_store(&started,1);await(&allow);lift_pause_idle_end(active);bytes[0]=0xcc;lift_pause_hle_end(f);lift_pause_guest_end();return 0;}
static void idle_test(void){reset();pthread_t t;CHECK(!pthread_create(&t,0,idle_hle,0));await(&started);uint64_t g=lift_pause_request();LiftPauseReport out;CHECK(!lift_pause_wait(g,1000000,&out)&&out.all_acked);atomic_store(&allow,1);usleep(1000);CHECK(!bytes[0]);CHECK(!lift_pause_resume(g,&out));CHECK(!pthread_join(t,0));CHECK(bytes[0]==0xcc);puts("HLE_IDLE admission resumes only after generation PASS");}
int main(void){setvbuf(stdout,0,_IONBF,0);active_test(0);active_test(1);idle_test();stress();LiftPauseReport out;lift_pause_snapshot(&out);CHECK(!out.registered&&!out.active&&!out.generation);puts("T65_CONTRACT PASS");return 0;}
