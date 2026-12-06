/* Exercise the actual coordinator and single-publication recorder. */
#include "lift_async_present.h"
#include "lift_overlap.h"
#include <assert.h>
#include <pthread.h>
#include <stdatomic.h>
#include <stdlib.h>
#include <time.h>
static uint64_t now(void){struct timespec t;clock_gettime(CLOCK_MONOTONIC,&t);return (uint64_t)t.tv_sec*1000000000+t.tv_nsec;}
static pthread_mutex_t gate=PTHREAD_MUTEX_INITIALIZER;
static pthread_cond_t cv=PTHREAD_COND_INITIALIZER;
static int released,cp_submit_ready;
static atomic_int completions;
static pthread_mutex_t cp_gate=PTHREAD_MUTEX_INITIALIZER;
static pthread_cond_t cp_cv=PTHREAD_COND_INITIALIZER;
static void *cp_waiter(void *p){
 (void)p;
 pthread_mutex_lock(&cp_gate);
 while(!cp_submit_ready){
  const uint64_t t0=lift_overlap_now();
  pthread_cond_wait(&cp_cv,&cp_gate);
  const uint64_t t1=lift_overlap_now();
  if(t1>t0)lift_overlap_cp_wait_add(t1-t0);
 }
 pthread_mutex_unlock(&cp_gate);
 return 0;
}
static void *producer(void *p){(void)p;lift_overlap_admit(1);for(int i=0;i<2000;i++)lift_overlap_event(OV_LABEL,i);lift_overlap_return(0);return 0;}
int lift_vc_is_cp_thread(void){return 0;}
void lift_render_flip_at(int32_t i,int64_t a,uint64_t addr){
 (void)a;(void)addr;
 lift_overlap_dependency(OV_BRIDGE_BEGIN);lift_overlap_event(OV_BRIDGE_END,0);
 lift_overlap_dependency(OV_API_BEGIN);lift_overlap_event(OV_API_END,0);
 lift_async_present_handoff();
 lift_overlap_event(OV_TICKET_BEGIN,42);
 pthread_mutex_lock(&gate);while(!released)pthread_cond_wait(&cv,&gate);pthread_mutex_unlock(&gate);
 lift_overlap_event(OV_TICKET_END,42);lift_overlap_event(OV_PRESENT_END,i==9?1:0);
 if(i==9)lift_async_present_result(-7);
}
static void done(const LiftAsyncPresent*p,int rc){assert(rc==(p->index==9?-7:0));atomic_fetch_add(&completions,1);}
int main(int argc,char **argv){
 assert(argc==3);int mode=atoi(argv[2]);
 lift_overlap_mark();lift_overlap_mark();
 if(mode==4){lift_overlap_admit(1);lift_overlap_return(1);FILE *f=fopen("/dev/full","w");assert(f);setvbuf(f,0,_IONBF,0);assert(lift_overlap_dump(f));assert(ferror(f));fclose(f);return 0;}
 else if(mode==3){uint64_t start=now();pthread_t threads[4];for(int i=0;i<4;i++)assert(!pthread_create(&threads[i],0,producer,0));for(int i=0;i<4;i++)assert(!pthread_join(threads[i],0));fprintf(stderr,"HOTPATH_8008_EVENTS_NS=%llu\n",(unsigned long long)(now()-start));}
 else if(mode==2){for(int i=0;i<100;i++){lift_overlap_admit(1);lift_overlap_return(0);}}
 else {
  pthread_t cp;assert(!pthread_create(&cp,0,cp_waiter,0));
  struct timespec ts={0,3000000};nanosleep(&ts,0);
  pthread_mutex_lock(&cp_gate);cp_submit_ready=1;pthread_cond_broadcast(&cp_cv);pthread_mutex_unlock(&cp_gate);
  assert(!pthread_join(cp,0));
  LiftAsyncPresent p={0};p.index=mode?9:0;
  lift_overlap_admit(1);assert(!lift_async_present_submit(&p,done));lift_overlap_return(0);
  assert(!atomic_load(&completions)); /* return precedes CP ticket completion */
  lift_overlap_dependency(OV_BRIDGE_BEGIN);lift_overlap_event(OV_BRIDGE_END,0);
  pthread_mutex_lock(&gate);released=1;pthread_cond_broadcast(&cv);pthread_mutex_unlock(&gate);
  lift_async_present_drain();lift_async_present_close();assert(atomic_load(&completions)==1);
 }
 FILE *f=fopen(argv[1],"w");assert(f);lift_overlap_dump(f);assert(!fclose(f));return 0;
}
