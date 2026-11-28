/* Real Audio3d -> HLE AudioOut -> native queue, deterministic wall clock.
 * The output wrapper injects Push work outside native submit; queue-full sleeps
 * advance clock and consume real grains. No production test hooks. */
#include <assert.h>
#include <stdio.h>
#include <string.h>
#include <time.h>
#include <unistd.h>
#include <sys/syscall.h>
#include <pthread.h>
#include <sched.h>
#include "lift_hle_io.c"
#include AUDIO_BACKEND_SOURCE
#include "lift_hle_io.h"
#include "lift_audio_timing.h"
static uint64_t now=1000000000ull,push_delay,dispatch_delay;
static int waiting,mutex_fail,guest_slot=3;
static unsigned slept,lines,event_lines;
static uint64_t measured[3][7],dropped;
static _Alignas(8) uint8_t guest[32768];
static uint32_t port;
static int realtime_mode,delay_kind,io_ready;
static uint64_t injected_wall,injected_cpu,observed_io;
static uint64_t real_ns(clockid_t);
int lift_audio_thread_sample(uint64_t *cpu,uint64_t *generation,uint64_t *wait){
 *generation=1;*wait=0;*cpu=realtime_mode?real_ns(CLOCK_THREAD_CPUTIME_ID):0;return 0;
}

static uint64_t real_ns(clockid_t id){struct timespec t;assert(!syscall(SYS_clock_gettime,id,&t));return (uint64_t)t.tv_sec*1000000000+t.tv_nsec;}
static void delay_real(int cpu){
 uint64_t w=real_ns(CLOCK_MONOTONIC),c=real_ns(CLOCK_THREAD_CPUTIME_ID);
 if(cpu){while(real_ns(CLOCK_THREAD_CPUTIME_ID)-c<80000000){} }
 else {struct timespec t={0,80000000};while(nanosleep(&t,&t)){} }
 injected_wall=real_ns(CLOCK_MONOTONIC)-w;injected_cpu=real_ns(CLOCK_THREAD_CPUTIME_ID)-c;
}
static void *io_holder(void *unused){(void)unused;
 lift_mutex_lock(&io_lock);__atomic_store_n(&io_ready,1,__ATOMIC_RELEASE);
 struct timespec t={0,80000000};nanosleep(&t,0);lift_mutex_unlock(&io_lock);return 0;
}

int me1_current_slot(void){return guest_slot;}
int clock_gettime(clockid_t id,struct timespec *t){(void)id;if(realtime_mode)return syscall(SYS_clock_gettime,CLOCK_MONOTONIC,t);t->tv_sec=now/1000000000;t->tv_nsec=now%1000000000;return 0;}
void lift_2c0_bind(const char *n,int g){(void)n;(void)g;}
void svcSleepThread(int64_t ns){
 (void)ns;assert(waiting);now+=30000000;slept++;
 if(!mutex_fail){int16_t tmp[LIFT_AUDIO_SAMPLES];assert(lift_audio_ring_pop(&ring[1],tmp));}
 mutex_fail=0;
}
void me1_yield(void){}
int mutexTryLock(Mutex *m){if(mutex_fail)return 0;assert(!m->locked);m->locked=1;return 1;}
void mutexUnlock(Mutex *m){assert(m->locked);m->locked=0;}
Result audoutInitialize(void){return 0;}void audoutExit(void){}
u32 audoutGetSampleRate(void){return 48000;}u32 audoutGetChannelCount(void){return 2;}
int audoutGetPcmFormat(void){return PcmFormat_Int16;}
Result audoutStartAudioOut(void){return 0;}Result audoutStopAudioOut(void){return 0;}
Result audoutAppendAudioOutBuffer(AudioOutBuffer *b){(void)b;return 0;}
Result audoutWaitPlayFinish(AudioOutBuffer **b,u32 *n,u64 timeout){(void)b;(void)n;(void)timeout;assert(0);return 1;}
Result threadCreate(Thread *t,void (*f)(void*),void *a,void *s,size_t z,int p,int c){(void)t;(void)f;(void)a;(void)s;(void)z;(void)p;(void)c;return 0;}
Result threadStart(Thread *t){(void)t;return 0;}Result threadWaitForExit(Thread *t){(void)t;return 0;}void threadClose(Thread *t){(void)t;}
extern int32_t __real_me1_audio_native_output(int32_t,const void *);
int32_t __wrap_me1_audio_native_output(int32_t h,const void *p){now+=push_delay;
 if(delay_kind==1 || delay_kind==2)delay_real(delay_kind==1);
 if(delay_kind==3){
  pthread_t thread;assert(!pthread_create(&thread,0,io_holder,0));
  while(!__atomic_load_n(&io_ready,__ATOMIC_ACQUIRE))sched_yield();
  uint64_t w=real_ns(CLOCK_MONOTONIC),c=real_ns(CLOCK_THREAD_CPUTIME_ID);
  int32_t rc=__real_me1_audio_native_output(h,p);
  injected_wall=real_ns(CLOCK_MONOTONIC)-w;injected_cpu=real_ns(CLOCK_THREAD_CPUTIME_ID)-c;
  assert(!pthread_join(thread,0));return rc;
 }
 return __real_me1_audio_native_output(h,p);}
static uint64_t field(const char *s,const char *k){const char *p=strstr(s,k);assert(p);return strtoull(p+strlen(k),0,10);}
static void sink(void *ctx,const char *s){
 (void)ctx;lines++;
 if(strstr(s,"LIFT_AUDIO_TIMING ")){
  unsigned op=field(s,"op=")-1;assert(op<3);
  const char *keys[]={"outside_ns=","dispatch_ns=","lock_ns=","body_ns=","native_ns=","full_ns=","mutex_ns="};
  for(unsigned k=0;k<7;k++)measured[op][k]=field(s,keys[k]);
 }
 if(strstr(s,"LIFT_AUDIO_TIMING_DETAIL ") && field(s,"op=")==3)observed_io=field(s,"io_lock_ns=");
 if(strstr(s,"LIFT_AUDIO_TIMING_EVENT ")){
  event_lines++;if(strstr(s,"kind=call"))assert(field(s,"port=")==0);else assert(strstr(s,"kind=empty") && field(s,"empty_index=")==0);assert(field(s,"tag=")>0);
  assert(field(s,"entry_ns=")>=field(s,"start_ns="));
  assert(field(s,"locked_ns=")>=field(s,"entry_ns="));
  assert(field(s,"end_ns=")>=field(s,"locked_ns="));
 }
 if(strstr(s,"LIFT_AUDIO_TIMING_EVENTS "))dropped=field(s,"dropped=");
 puts(s);
}
static uint32_t call(const char *n,uint64_t x,uint64_t y,uint64_t z,uint64_t w,uint64_t v){
 uint64_t a[38]={0},r=~0ull;a[5]=x;a[4]=y;a[3]=z;a[2]=w;a[10]=v;
 unsigned op=lift_audio_timing_op(n);LiftAudioTiming scope;
 if(op){lift_audio_timing_dispatch_begin(&scope,(unsigned)x,op,0x1234);now+=dispatch_delay;}
 assert(me1_io_hle(n,a,guest,sizeof guest,&r));
 if(op)lift_audio_timing_dispatch_end(&scope);
 return (uint32_t)r;
}
#define C(n,x,y,z,w,v) call("sceAudio3d" n,x,y,z,w,v)
static void produce(void){
 assert(!C("BedWrite",port,2,0,4096,1024));
 assert(!C("PortAdvance",port,0,0,0,0));
 assert(!C("PortPush",port,1,0,0,0));
}
int main(int argc,char **argv){
 assert(argc==2);unsigned mode=atoi(argv[1]);assert(mode<=13);guest_slot=18;realtime_mode=mode>=9;
 assert(lift_audio_open());
 /* Reserve slot0; Audio3d port0 must correlate with slot1. */
 assert((call("sceAudioOutOpen",255,0,0,1024,48000)&0xffff)==0);
 assert(!C("Initialize",0,0,0,0,0));assert(!C("GetDefaultOpenParameters",256,0,0,0,0));
 uint32_t grain=1024,depth=3;memcpy(guest+264,&grain,4);memcpy(guest+276,&depth,4);
 assert(!C("PortOpen",255,256,512,0,0));memcpy(&port,guest+512,4);
 for(unsigned i=0;i<4096;i+=2){int16_t v=8192;memcpy(guest+4096+i,&v,2);}
 produce();produce();produce(); /* two mixed blocks retained, slot1 now opened */
 assert(lift_audio_ring_count(&ring[1])==4);
 if(mode==1)now+=60000000;            /* outside observed audio HLE */
 if(mode==2)dispatch_delay=70000000; /* before HLE entry */
 if(mode==3)push_delay=80000000;     /* inside real Push */
 if(mode==4){int16_t v[LIFT_AUDIO_SAMPLES]={0};while(lift_audio_ring_count(&ring[1])<16)assert(lift_audio_ring_push(&ring[1],v));waiting=1;}
 if(mode==5){waiting=1;mutex_fail=1;}
 if(mode>=9){
  realtime_mode=1;
  if(mode==12 || mode==13)delay_real(mode==12);
  else delay_kind=mode==9?1:mode==10?2:3;
 }
 produce();
 if(mode==6){ /* exception flood: record8, drop remainder, no sink until poll */
  push_delay=30000000;
  for(unsigned i=0;i<20;i++){
   while(lift_audio_ring_count(&ring[1])){int16_t v[LIFT_AUDIO_SAMPLES];assert(lift_audio_ring_pop(&ring[1],v));}
   produce();
  }
 }
 if(mode==7){ /* new guest owner and reopened port must not inherit outside gaps */
  guest_slot=4;now+=1000000000;produce();guest_slot=3;
  assert(!C("PortClose",port,0,0,0,0));now+=1000000000;
  assert(!C("PortOpen",255,256,512,0,0));memcpy(&port,guest+512,4);produce();
 }
 if(mode==8){now+=90000000;lift_audio_cadence_empty(0,now);}
 assert(!lines);
 AudioDiagReader reader={0};
 assert(lift_audio_diag_poll(&reader,10000,sink,NULL)==1);
 if(mode<=5){
  assert(measured[0][0]==(mode==1?60000000:0));
  for(unsigned op=0;op<3;op++){
   assert(measured[op][1]==(mode==2?70000000:0));
   assert(!measured[op][2]);
  }
  assert(measured[2][3]==(mode==3?80000000:mode==4?120000000:mode==5?30000000:0));
  assert(measured[2][4]==(mode==4?120000000:mode==5?30000000:0));
  assert(measured[2][5]==(mode==4?120000000:0));
  assert(measured[2][6]==(mode==5?30000000:0));
  assert(slept==(mode==4?4:mode==5?1:0));
 }
 if(mode>=9){
  uint64_t observed=mode>=12?measured[0][0]:measured[2][3]-measured[2][4];
  assert(injected_wall>=70000000 && observed>=60000000);
  if(mode==9 || mode==12)assert(injected_cpu>=80000000);
  else assert(injected_cpu<injected_wall/2);
  assert(measured[2][5]==0 && measured[2][6]==0);
  if(mode==11)assert(observed_io>=60000000 && observed_io<=measured[2][3]);
  printf("T731_IO_OBSERVED mode=%u io_lock_ns=%llu\n",mode,(unsigned long long)observed_io);
  printf("T728_CAUSAL_CONTROL mode=%u observed_ns=%llu injected_wall_ns=%llu injected_cpu_ns=%llu native_ns=%llu full_ns=%llu mutex_ns=%llu\n",mode,(unsigned long long)observed,(unsigned long long)injected_wall,(unsigned long long)injected_cpu,(unsigned long long)measured[2][4],(unsigned long long)measured[2][5],(unsigned long long)measured[2][6]);
 }
 if(mode==6){assert(event_lines==8 && dropped>=12);}
 if(mode==7){assert(!measured[0][0]);}
 if(mode==8){assert(event_lines==1 && !dropped);}
 /* Reader may run faster than sampler: new stream itself remains <=1/5s. */
 unsigned old_events=event_lines;
 assert(lift_audio_diag_poll(&reader,11000,sink,NULL)==1);
 assert(event_lines==old_events);
 assert(lift_audio_diag_poll(&reader,15000,sink,NULL)==1);
 assert(event_lines<=old_events+8);
 AudioDiagSnapshot snap;lift_audio_diag_snapshot(&snap);assert(!snap.backend[AB_ERRORS]);
 printf("T710_REAL_PATH_PHASE_SEPARATION_PASS mode=%u sleeps=%u dropped=%llu",mode,slept,(unsigned long long)dropped);putchar(10);
 lift_audio_test_shutdown();return 0;
}
