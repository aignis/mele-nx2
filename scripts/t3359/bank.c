#include "lift_threads.c"
#include <assert.h>
#include <sys/mman.h>
uint8_t *guest;
void lift_2c0_bind(const char *name,int main){(void)name;(void)main;}
void *recomp_lookup_guest(uint64_t rip){return (void*)(uintptr_t)rip;}
uint64_t call_guest_thread(uint64_t fn,uint64_t base,uint64_t sp,uint64_t fs,uint64_t arg){(void)base;(void)sp;(void)fs;return ((uint64_t(*)(uint64_t))fn)(arg);}
static int sem,other,order[8],norder,rc[8];
static uint64_t worker(uint64_t arg){
 int i=(int)arg;rc[i]=me1_sema_wait_full(sem,i==0?3:1,NULL,100);
 order[norder++]=i;return 0xabc+i;
}
static void drain(int slot){assert(me1_thread_join(slot)==0xabc+(int)g_threads[slot].guest_arg);}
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
static uint64_t sleeping_worker(uint64_t arg){(void)arg;me1_coop_sleep_ns(10000000);return 0xabc;}
static int native_bank(void){
 setenv("ME1_COOP_SEMA_PARK","1",1);me1_threads_init(0);lift_preemptive_mode=1;
 sem=me1_sema_create_ex(0,8,1);other=me1_sema_create(0);
 pthread_t t[3];
 for(int round=0;round<100;round++){
  for(int i=0;i<3;i++){rc[i]=SEMA_PENDING;assert(!pthread_create(&t[i],NULL,native_waiter,(void*)(intptr_t)i));}
  await_queue(sem,2);await_queue(other,1);
  assert(me1_sema_signal_n(sem,2)==0);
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
 if(argc>1 && !strcmp(argv[1],"native"))return native_bank();
 if(argc>1)setenv("ME1_COOP_SEMA_PARK","1",1);else unsetenv("ME1_COOP_SEMA_PARK");
 guest=mmap(NULL,0x10000000,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_ANONYMOUS,-1,0);assert(guest!=MAP_FAILED);
 me1_threads_init(0x100000);me1_threads_activate_main();
 sem=me1_sema_create_ex(0,8,1);other=me1_sema_create(0);
 int a=me1_thread_create((uint64_t)worker,0),b=me1_thread_create((uint64_t)worker,1);assert(a==0&&b==1);
 me1_switch_to(a);me1_switch_to(b);assert(norder==0);
 unsigned long long before=lift_thread_switches;
 for(int i=0;i<5;i++)me1_yield();
 if(coop_wait_enabled)assert(lift_thread_switches==before);
 assert(me1_sema_signal_n(other,1)==0);assert(norder==0);
 assert(me1_sema_signal_n(sem,1)==0);me1_yield();assert(norder==1&&order[0]==1&&rc[1]==0);
 assert(me1_sema_signal_n(sem,3)==0);me1_yield();assert(norder==2&&order[1]==0&&rc[0]==0);
 drain(a);drain(b);
 // Cancellation and delete/recreate resolve the old stack waiter only.
 a=me1_thread_create((uint64_t)worker,0);me1_switch_to(a);int count=0;
 assert(me1_sema_cancel(sem,0,&count)==0&&count==1);me1_yield();assert(rc[0]==SCE_SEMA_ECANCELED);drain(a);
 a=me1_thread_create((uint64_t)worker,0);me1_switch_to(a);
 assert(me1_sema_delete(sem)==0);assert(me1_sema_create_ex(4,8,1)==sem);me1_yield();assert(rc[0]==SCE_SEMA_EACCES);drain(a);
 assert(me1_sema_poll(sem,4)==0);
 if(coop_wait_enabled){
  uint32_t us=1500;uint64_t start=wait_now_ns();assert(me1_sema_wait_full(sem,1,&us,100)==SCE_SEMA_ETIMEDOUT);assert(us==0&&wait_now_ns()-start>=1500000);
  start=wait_now_ns();assert(me1_coop_sleep_ns(1200000)==1&&wait_now_ns()-start>=1200000);assert(lift_coop_idle>0);
  // A sleeping fiber cannot pause a runnable main owner.
  int sleeper=me1_thread_create((uint64_t)sleeping_worker,0);me1_switch_to(sleeper);
  unsigned long long idle=lift_coop_idle;
  for(int j=0;j<20;j++)me1_yield();
  assert(lift_coop_idle==idle);drain(sleeper);
  // Signal before scheduling cannot be overwritten by park publication.
  for(int i=0;i<50;i++){assert(me1_sema_signal(sem)==0);us=10;assert(me1_sema_wait_full(sem,1,&us,100)==0);}
 }
 printf("PASS park=%d switches=%llu parks=%llu skips=%llu idle=%llu\n",coop_wait_enabled,(unsigned long long)lift_thread_switches,lift_coop_parks,lift_coop_skips,lift_coop_idle);
}
