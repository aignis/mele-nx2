#include "lift_safe_dispatch.h"
#include <assert.h>
#include <pthread.h>
#include <sched.h>
#include <stdio.h>
#include <stdlib.h>
#include <unistd.h>
#include <sys/wait.h>
#include <string.h>
static void a(void){}static void b(void){}static void c(void){}
static const LiftSafeRow rows[]={
 {0x1000,0x1000,(uintptr_t)a,1,1},{0x1000,0x1000,(uintptr_t)b,2,2},
 {0x1010,0x1000,(uintptr_t)b,2,2},{0x1020,0x1000,(uintptr_t)c,3,3},
 {0x1030,0x1000,(uintptr_t)b,2,2},{0x1030,0x1000,(uintptr_t)c,2,2},
 {0x1040,0x1000,(uintptr_t)b,2,2},{0x1040,0x2000,(uintptr_t)c,2,2},
 {0x2000,0x2000,(uintptr_t)a,1,1}};
static void aborter(void*x){(void)x;abort();}
static void init(LiftSafeState*s,uint64_t mask){assert(lift_safe_init(s,rows,sizeof rows/sizeof rows[0],mask));for(unsigned i=0;i<64;i++)if(mask&(UINT64_C(1)<<i))assert(lift_safe_register(s,i));assert(lift_safe_arm(s));}
static LiftSafeFrame frame(uint64_t target,unsigned op){LiftSafeFrame f={0};f.target=target;f.owner=0x1000;f.site=0x1234;f.operation=op;f.gpr[4]=UINT64_MAX;return f;}
static void resolve_cases(void){
 LiftSafeState s;init(&s,1);assert(lift_safe_bind(&s,0,aborter,0));
 for(unsigned k=0;k<10000;k++){
  LiftSafeFrame f=frame(0x1000,1);LiftSafeResult r=lift_safe_resolve_frame(&f);assert(r.host==(uintptr_t)a && r.mode==1);
  f=frame(0x1000,2);r=lift_safe_resolve_frame(&f);assert(r.host==(uintptr_t)b && r.mode==2);
  f=frame(0x1020,1);r=lift_safe_resolve_frame(&f);assert(r.host==(uintptr_t)c && r.mode==3);
  f=frame(0x1040,2);f.owner=0x2000;r=lift_safe_resolve_frame(&f);assert(r.host==(uintptr_t)c && r.mode==2);
 }
 assert(atomic_load(&s.entries)==10000 && atomic_load(&s.locals)==20000 && atomic_load(&s.veneers)==10000);lift_safe_unbind();
 struct{uint64_t rip,owner;unsigned op,error;}bad[]={{0x1001,0x1000,1,1},{0x1010,0x1000,1,1},{0x1020,0x1000,2,1},{0x1030,0x1000,2,2},{0x1010,0x2000,2,1},{0x1040,0x3000,2,1},{UINT64_MAX,0x1000,2,1},{0x1000,0x1000,9,1}};
 for(unsigned k=0;k<sizeof bad/sizeof bad[0];k++){
  init(&s,1);assert(lift_safe_bind(&s,0,aborter,0));LiftSafeFrame f=frame(bad[k].rip,bad[k].op);f.owner=bad[k].owner;LiftSafeResult r=lift_safe_resolve_frame(&f);assert(!r.host && f.error==bad[k].error);assert(atomic_load(&s.fault_state)==2 && s.fault.target==bad[k].rip && s.fault.gpr[4]==UINT64_MAX);LiftSafeFrame original=s.fault;f.target=0xdead;assert(!lift_safe_resolve_frame(&f).host);assert(memcmp(&original,&s.fault,sizeof original)==0);assert(!lift_safe_enter(&s));lift_safe_unbind();assert(lift_safe_poll(&s,0)==LIFT_SAFE_QUIESCENT);
 }
 LiftSafeRow invalid=rows[0];invalid.abi=2;assert(!lift_safe_init(&s,&invalid,1,1));assert(!lift_safe_init(&s,rows,0,1));
 assert(lift_safe_init(&s,rows,9,3));assert(lift_safe_register(&s,0));assert(!lift_safe_arm(&s));assert(!lift_safe_bind(&s,0,aborter,0));assert(lift_safe_register(&s,1));assert(lift_safe_arm(&s));assert(!lift_safe_register(&s,2));
}
#define N 8
static pthread_barrier_t barrier;
struct Worker{LiftSafeState*s;unsigned id;uint64_t entries,locals;int fail;};
static void*worker(void*v){struct Worker*w=v;assert(lift_safe_bind(w->s,w->id,aborter,0));pthread_barrier_wait(&barrier);for(unsigned j=0;j<10000;j++){
 if(lift_safe_stop_requested(w->s))break;LiftSafeFrame f=frame(w->fail?0xbad000+w->id:0x1000,(j&1)?1:2);f.site=0x5000+w->id;f.gpr[4]=UINT64_MAX-w->id;LiftSafeResult r=lift_safe_resolve_frame(&f);if(!r.host)break;if(j&1){assert(r.mode==1);w->entries++;}else{assert(r.mode==2);w->locals++;}}
 lift_safe_unbind();return 0;}
static int count_close(void*v){atomic_fetch_add((_Atomic unsigned*)v,1);return 1;}
static void*closer(void*v){void**a=v;lift_safe_close_once(a[0],count_close,a[1]);return 0;}
static void concurrent(int fail){LiftSafeState s;init(&s,(1u<<N)-1);pthread_t ts[N];struct Worker ws[N]={0};pthread_barrier_init(&barrier,0,N);
 for(unsigned i=0;i<N;i++){ws[i].s=&s;ws[i].id=i;ws[i].fail=fail;assert(!pthread_create(&ts[i],0,worker,&ws[i]));}for(unsigned i=0;i<N;i++)pthread_join(ts[i],0);pthread_barrier_destroy(&barrier);
 if(!fail){assert(!lift_safe_stop_requested(&s));uint64_t e=0,l=0;for(unsigned i=0;i<N;i++){e+=ws[i].entries;l+=ws[i].locals;}assert(atomic_load(&s.entries)==e && atomic_load(&s.locals)==l);lift_safe_request_stop(&s);for(unsigned i=0;i<N;i++)assert(lift_safe_acknowledge(&s,i));}
 else{assert(atomic_load(&s.fault_state)==2);assert(s.fault.target>=0xbad000 && s.fault.target<0xbad000+N);unsigned id=(unsigned)(s.fault.target-0xbad000);assert(s.fault.site==0x5000+id && s.fault.gpr[4]==UINT64_MAX-id);}
 assert(lift_safe_poll(&s,0)==LIFT_SAFE_QUIESCENT);_Atomic unsigned closed=0;void*args[]={&s,&closed};for(unsigned i=0;i<N;i++)assert(!pthread_create(&ts[i],0,closer,args));for(unsigned i=0;i<N;i++)pthread_join(ts[i],0);assert(atomic_load(&closed)==1 && lift_safe_poll(&s,0)==LIFT_SAFE_CLEAN);
}
static pthread_mutex_t lock=PTHREAD_MUTEX_INITIALIZER;static pthread_cond_t cv=PTHREAD_COND_INITIALIZER;static int ready,release_worker;
static void*blocked(void*v){LiftSafeState*s=v;assert(lift_safe_bind(s,1,aborter,0));pthread_mutex_lock(&lock);ready=1;pthread_cond_broadcast(&cv);while(!release_worker)pthread_cond_wait(&cv,&lock);pthread_mutex_unlock(&lock);lift_safe_unbind();return 0;}
static void partial(void){LiftSafeState s;init(&s,3);assert(lift_safe_bind(&s,0,aborter,0));pthread_t t;ready=release_worker=0;assert(!pthread_create(&t,0,blocked,&s));pthread_mutex_lock(&lock);while(!ready)pthread_cond_wait(&cv,&lock);pthread_mutex_unlock(&lock);
 LiftSafeFrame f=frame(UINT64_MAX,2);assert(!lift_safe_resolve_frame(&f).host);lift_safe_unbind();assert(lift_safe_poll(&s,0)==LIFT_SAFE_STOPPING);assert(lift_safe_poll(&s,1)==LIFT_SAFE_PARTIAL);_Atomic unsigned closed=0;assert(!lift_safe_close_once(&s,count_close,&closed));assert(!atomic_load(&closed));pthread_mutex_lock(&lock);release_worker=1;pthread_cond_signal(&cv);pthread_mutex_unlock(&lock);pthread_join(t,0);assert(lift_safe_poll(&s,0)==LIFT_SAFE_PARTIAL);assert(!lift_safe_close_once(&s,count_close,&closed));
 init(&s,1);assert(lift_safe_bind(&s,0,aborter,0));lift_safe_request_stop(&s);lift_safe_unbind();assert(lift_safe_poll(&s,1)==LIFT_SAFE_PARTIAL);assert(!lift_safe_close_once(&s,count_close,&closed));
}
static int close_ready,close_release;
static int blocked_close(void*v){(void)v;pthread_mutex_lock(&lock);close_ready=1;pthread_cond_broadcast(&cv);while(!close_release)pthread_cond_wait(&cv,&lock);pthread_mutex_unlock(&lock);return 1;}
static void*close_worker(void*v){lift_safe_close_once(v,blocked_close,0);return 0;}
static int failed_close(void*v){(void)v;return 0;}
static void closing_deadline(void){LiftSafeState s;init(&s,1);assert(lift_safe_bind(&s,0,aborter,0));lift_safe_request_stop(&s);lift_safe_unbind();assert(lift_safe_poll(&s,0)==LIFT_SAFE_QUIESCENT);close_ready=close_release=0;pthread_t t;assert(!pthread_create(&t,0,close_worker,&s));pthread_mutex_lock(&lock);while(!close_ready)pthread_cond_wait(&cv,&lock);pthread_mutex_unlock(&lock);assert(lift_safe_poll(&s,0)==LIFT_SAFE_CLOSING);assert(lift_safe_poll(&s,1)==LIFT_SAFE_PARTIAL);pthread_mutex_lock(&lock);close_release=1;pthread_cond_signal(&cv);pthread_mutex_unlock(&lock);pthread_join(t,0);assert(lift_safe_poll(&s,0)==LIFT_SAFE_PARTIAL);init(&s,1);assert(lift_safe_bind(&s,0,aborter,0));lift_safe_request_stop(&s);lift_safe_unbind();assert(!lift_safe_close_once(&s,failed_close,0));assert(lift_safe_poll(&s,0)==LIFT_SAFE_PARTIAL);}
static void orphan(void){pid_t pid=fork();assert(pid>=0);if(!pid){LiftSafeFrame f=frame(0xdead,2);f.site=0x4567;assert(!lift_safe_resolve_frame(&f).host);LiftSafeFrame saved;assert(lift_safe_orphan_snapshot(&saved));assert(saved.target==0xdead && saved.site==0x4567 && saved.gpr[4]==UINT64_MAX);LiftSafeState s;init(&s,1);assert(!lift_safe_enter(&s));assert(lift_safe_poll(&s,0)==LIFT_SAFE_PARTIAL);assert(lift_safe_poll(&s,1)==LIFT_SAFE_PARTIAL);_exit(0);}int status;assert(waitpid(pid,&status,0)==pid && WIFEXITED(status) && WEXITSTATUS(status)==0);}
int main(void){resolve_cases();for(unsigned i=0;i<8;i++){concurrent(0);concurrent(1);}partial();closing_deadline();orphan();puts("PASS exact typed resolution, 640000 concurrent lookups, first-fault publication, producer admission, close-once and blocked-worker terminal PARTIAL");return 0;}
