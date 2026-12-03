/* Directed scheduler is test instrumentation, never a queue lock. */
#define _GNU_SOURCE
#include <pthread.h>
#include <stdatomic.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <signal.h>
#include <unistd.h>
#include <sched.h>
_Thread_local unsigned char lift_host_main_context_v2[832];
_Thread_local void *lift_host_active_context_v2;
extern void give_back(void *,uint64_t);
extern uint64_t observe(void *);
static void *arena;
static uint64_t W,cap=8,request=3;
static _Atomic int phase;
static int reverse;
static uint64_t starts[2],ends[2];
static int admitted[2];
static void timeout_handler(int n){(void)n;const char msg[]="WATCHDOG callback_waits_for_own_consumer\n";write(1,msg,sizeof(msg)-1);_exit(124);}
static void logevent(int actor,const char *op,uint64_t a,uint64_t b){printf("actor=%d event=%s a=%lu b=%lu\n",actor,op,a,b);}
static int reserve(int actor,uint64_t size,uint64_t *start,uint64_t *end){
 uint64_t w=W,r=observe(arena);*start=w==cap?0:w;*end=*start+size;if(*end>cap)*end=cap;
 int ok=r==w||r<*start||r>*end;
 logevent(actor,ok?"admit":"space_pressure",*start,*end);return ok;
}
static void *producer(void *arg){
 int k=(int)(intptr_t)arg,step=k^reverse;
 while(atomic_load(&phase)!=step)sched_yield();
 admitted[k]=reserve(k,request,&starts[k],&ends[k]);
 atomic_store(&phase,step+1);
 /* Both must have reserved before either publishes W. No exclusion added. */
 while(atomic_load(&phase)<2)sched_yield();
 return 0;
}
static void init(uint64_t w,uint64_t r){W=w;*(uint64_t *)((char*)arena+0x27477b8)=r;atomic_store(&phase,0);}
static int pair(const char *scenario){
 if(!strcmp(scenario,"pair_wrap"))init(cap,cap);
 else if(!strcmp(scenario,"pair_pressure")){init(5,2);request=5;}
 else init(0,0);
 pthread_t t[2];for(int k=0;k<2;k++)if(pthread_create(&t[k],0,producer,(void*)(intptr_t)k))return 3;
 for(int k=0;k<2;k++)if(pthread_join(t[k],0))return 4;
 int collision=admitted[0]&&admitted[1]&&starts[0]<ends[1]&&starts[1]<ends[0];
 /* Publish the two identical claimed intervals in a reproducible trace. */
 for(int k=0;k<2;k++){W=ends[k];logevent(k,"publish_W",W,0);}
 printf("RESULT ownership_collision=%d admitted=%d,%d wrap=%d padding=%d\n",collision,admitted[0],admitted[1],!strcmp(scenario,"pair_wrap"),!strcmp(scenario,"pair_pressure"));
 return collision?0:5;
}
static int reenter(void){
 init(0,0);uint64_t a,b,c,d;
 int outer=reserve(0,3,&a,&b);logevent(0,"callback_enter_before_publication",a,b);
 int nested=reserve(1,3,&c,&d);W=d;logevent(1,"publish_W",W,0);W=b;logevent(0,"publish_W",W,0);
 int collision=outer&&nested&&a<d&&c<b;
 printf("RESULT ownership_collision=%d callback=1\n",collision);return collision?0:6;
}
static int callback_room(void){
 init(3,0);uint64_t a,b;logevent(0,"consumer_callback_enter_before_return_R",0,3);
 if(!reserve(1,2,&a,&b)||a!=3||b!=5)return 13;
 W=b;logevent(1,"callback_publish_W",W,0);give_back(arena,3);
 if(observe(arena)!=3||W!=5)return 14;
 puts("RESULT callback_with_room_pass=1 pending_interval=3,5");return 0;
}
static int pressure(void){
 init(cap,0);logevent(0,"consumer_callback_enter_before_return_R",0,cap);
 uint64_t a,b;int ok=reserve(1,3,&a,&b);if(ok)return 7;
 /* No other consumer can return space while its callback waits for space. */
 puts("event=callback_waiting_for_space consumer_return_is_after_callback");
 for(;;){uint64_t r=observe(arena);if(r!=0)return 8;sched_yield();}
}
static int sequential(unsigned rounds){
 unsigned wraps=0,padding=0,pressure_count=0;uint64_t start,end;
 init(0,0);
 for(unsigned n=0;n<rounds;n++){
  uint64_t old=W,size=1+(n*17u%5);
  if(!reserve(0,size,&start,&end))return 9;
  if(old==cap){wraps++;/* Model existing fenced wrap reset, not a new return barrier. */
   __asm__ volatile("dmb ish" ::: "memory");*(uint64_t*)((char*)arena+0x27477b8)=0;
  }
  padding+=end-start<size;W=end;logevent(0,"publish_W",W,n);
  /* Outstanding live interval must never be admitted again. */
  uint64_t a,b;if(!reserve(1,cap,&a,&b))pressure_count++;
  give_back(arena,end-start);
  if(observe(arena)!=W)return 10;
 }
 printf("RESULT sequential_pass=1 rounds=%u wraps=%u padding=%u pressure=%u\n",rounds,wraps,padding,pressure_count);return wraps&&padding&&pressure_count?0:11;
}
int main(int argc,char **argv){
 reverse=argc>3?atoi(argv[3])&1:0;setbuf(stdout,0);signal(SIGALRM,timeout_handler);alarm(5);
 arena=calloc(1,0x2748000);if(!arena||argc<2)return 2;
 if(!strncmp(argv[1],"pair_",5))return pair(argv[1]);
 if(!strcmp(argv[1],"reenter"))return reenter();
 if(!strcmp(argv[1],"callback_room"))return callback_room();
 if(!strcmp(argv[1],"callback_pressure"))return pressure();
 if(!strcmp(argv[1],"sequential"))return sequential(argc>2?atoi(argv[2]):1000);
 return 12;
}
