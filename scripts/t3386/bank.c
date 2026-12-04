#include "lift_threads.c"
#include <assert.h>
#include <sys/mman.h>
uint8_t *guest;
void lift_2c0_bind(const char*n,int m){(void)n;(void)m;}
void *recomp_lookup_guest(uint64_t f){return (void*)(uintptr_t)f;}
uint64_t call_guest_thread(uint64_t f,uint64_t b,uint64_t s,uint64_t t,uint64_t a){return ((uint64_t(*)(uint64_t))f)(a);}
static unsigned count[3],seq[4096],nseq;
static uint64_t worker(uint64_t a){for(int i=0;i<100;i++){count[a]++;seq[nseq++]=a;me1_yield();}return 10+a;}
int main(int argc,char **argv){
 if(argc>1)setenv("ME1_COOP_DRAW_PRIORITY","1",1);else unsetenv("ME1_COOP_DRAW_PRIORITY");
 guest=mmap(NULL,0x10000000,3,MAP_PRIVATE|MAP_ANONYMOUS,-1,0);assert(guest!=MAP_FAILED);
 me1_threads_init(0x100000);memcpy(guest+0x100,"RenderingThread",16);
 for(int i=0;i<3;i++)assert(me1_thread_create((uint64_t)worker,i)==i);
 g_current_idx=2;me1_thread_observe_draw();g_current_idx=-1;assert(draw_thread[2]&&lift_draw_priority_matches==1);
 for(int i=0;i<30;i++)me1_yield();
 assert(count[0]>0&&count[1]>0&&count[2]>0);
 if(draw_priority_enabled){assert(seq[0]==2);assert(count[2]>count[0]&&count[2]>count[1]);assert(lift_draw_priority_turns>0);}
 else {assert(seq[0]==0);assert(!lift_draw_priority_turns);}
 printf("ORDER on=%d counts=%u,%u,%u prefix=",draw_priority_enabled,count[0],count[1],count[2]);for(int i=0;i<20;i++)printf("%u,",seq[i]);puts("");
 for(int i=0;i<3;i++)assert(me1_thread_join(i)==10+i);
 assert(me1_thread_create((uint64_t)worker,0)==0);assert(!draw_thread[0]);
 // Reuse of the actual draw slot must not inherit classification.
 assert(me1_thread_create((uint64_t)worker,1)==1);assert(me1_thread_create((uint64_t)worker,2)==2);assert(!draw_thread[2]);
 g_current_idx=-1;me1_thread_observe_draw();assert(!draw_thread[2]);
 g_current_idx=2;me1_thread_observe_draw();g_current_idx=-1;assert(draw_thread[2]);
 // Every runnable slot (including main) must be selected within two full rounds.
 for(int i=0;i<THREAD_MAX;i++){g_threads[i].state=TH_RUNNABLE;draw_thread[i]=i==2;}
 unsigned visits[THREAD_MAX+1]={0};int cur=-1;g_main_state=TH_RUNNING;
 for(int j=0;j<4*(THREAD_MAX+1);j++){
  int next=draw_pick_locked(cur);assert(next>=-1&&next<THREAD_MAX&&next!=cur);
  if(cur<0)g_main_state=TH_RUNNABLE;else g_threads[cur].state=TH_RUNNABLE;
  if(next<0)g_main_state=TH_RUNNING;else g_threads[next].state=TH_RUNNING;
  visits[next+1]++;cur=next;
 }
 for(int i=0;i<=THREAD_MAX;i++)assert(visits[i]>0);
 g_threads[2].state=TH_DONE;for(int j=0;j<100;j++){int n=draw_pick_locked(-1);assert(n!=2);}
 puts("PASS actual ARM64 context turns, fairness 49 slots, completed draw excluded, submit identity and reuse");
}
