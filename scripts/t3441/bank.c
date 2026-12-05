#include "lift_threads.c"
#include <assert.h>
#include <sys/mman.h>
uint8_t *guest;
void lift_2c0_bind(const char *name,int main){(void)name;(void)main;}
void *recomp_lookup_guest(uint64_t rip){return (void*)(uintptr_t)rip;}
uint64_t call_guest_thread(uint64_t fn,uint64_t base,uint64_t sp,uint64_t fs,uint64_t arg){(void)base;(void)sp;(void)fs;return ((uint64_t(*)(uint64_t))fn)(arg);}
static int sem,other,order[8],norder,rc[8];
static void *native_waiter(void *arg){
 int i=(int)(intptr_t)arg;g_current_idx=i;lift_preemptive_mode=1;
 uint32_t us=3000000;rc[i]=me1_sema_wait_full(i==2?other:sem,1,&us,100);
 return NULL;
}
static void await_queue(int id,int count){
 for(unsigned k=0;k<200000;k++){
  lift_mutex_lock(&sema_lock);int n=0;for(SemaWaiter*w=g_semas[id].waiters;w;w=w->next)n++;lift_mutex_unlock(&sema_lock);
  if(n==count)return;sched_yield();
 }assert(!"queue publication timeout");
}
static int native_bank(void){
 unsetenv("ME1_COOP_SEMA_PARK");me1_threads_init(0);lift_preemptive_mode=1;
 sem=me1_sema_create_ex(0,8,1);other=me1_sema_create(0);
 pthread_t t[3];
 for(int round=0;round<100;round++){
  for(int i=0;i<3;i++){rc[i]=SEMA_PENDING;assert(!pthread_create(&t[i],NULL,native_waiter,(void*)(intptr_t)i));}
  await_queue(sem,2);await_queue(other,1);
  /* A signaler need not be a guest/native-mode waiter itself. */
  lift_preemptive_mode=0;assert(me1_sema_signal_n(sem,2)==0);lift_preemptive_mode=1;
  pthread_join(t[0],NULL);pthread_join(t[1],NULL);assert(rc[0]==0&&rc[1]==0);
  lift_mutex_lock(&sema_lock);assert(g_semas[other].waiters&&g_semas[other].waiters->result==SEMA_PENDING);lift_mutex_unlock(&sema_lock);
  int count=0;assert(me1_sema_cancel(other,0,&count)==0&&count==1);pthread_join(t[2],NULL);assert(rc[2]==SCE_SEMA_ECANCELED);
 }
 assert(!pthread_create(&t[0],NULL,native_waiter,0));await_queue(sem,1);
 assert(me1_sema_delete(sem)==0);assert(me1_sema_create_ex(1,8,1)==sem);pthread_join(t[0],NULL);assert(rc[0]==SCE_SEMA_EACCES);assert(me1_sema_poll(sem,1)==0);
 uint32_t us=1000;assert(me1_sema_wait_full(sem,1,&us,100)==SCE_SEMA_ETIMEDOUT&&us==0);
 assert(me1_sema_delete(sem)==0);sem=me1_sema_create_ex(0,8,0);
 g_threads[0].ps4_priority=700;g_threads[1].ps4_priority=500;
 assert(!pthread_create(&t[0],NULL,native_waiter,0));await_queue(sem,1);
 assert(!pthread_create(&t[1],NULL,native_waiter,(void*)1));await_queue(sem,2);
 assert(me1_sema_signal_n(sem,1)==0);pthread_join(t[1],NULL);assert(rc[1]==0);
 int count=0;assert(me1_sema_cancel(sem,0,&count)==0&&count==1);pthread_join(t[0],NULL);assert(rc[0]==SCE_SEMA_ECANCELED);
 puts("PASS native per-ID conditions 300 contended waits, cancel, delete/reuse, timeout, priority");return 0;
}
int main(int argc,char **argv){
 assert(argc==2);int on=!strcmp(argv[1],"on");
 if(on)setenv("ME1_NATIVE_SEMA_BY_ID","1",1);else unsetenv("ME1_NATIVE_SEMA_BY_ID");
 int r=native_bank();assert(native_sema_by_id==on);
 assert(on?(native_sema_id_waits>=304&&native_sema_id_wakes>=200):(!native_sema_id_waits&&!native_sema_id_wakes));
 printf("BRANCH by_id=%d waits=%llu wakes=%llu native=%d\n",native_sema_by_id,(unsigned long long)native_sema_id_waits,(unsigned long long)native_sema_id_wakes,lift_preemptive_mode);
 return r;
}
