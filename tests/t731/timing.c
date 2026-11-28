/* Real Audio3d -> HLE AudioOut -> native queue, deterministic wall clock.
 * The output wrapper injects Push work outside native submit; queue-full sleeps
 * advance clock and consume real grains. No production test hooks. */
#include <assert.h>
#include <stdio.h>
#include <string.h>
#include <time.h>
#include AUDIO_BACKEND_SOURCE
#include "lift_hle_io.h"
#include "lift_audio_timing.h"
static uint64_t now=1000000000ull,push_delay,dispatch_delay;
static int waiting,mutex_fail,guest_slot=3;
static unsigned slept,lines,event_lines;
static uint64_t measured[3][7],dropped;
static _Alignas(8) uint8_t guest[32768];
static uint32_t port;
static uint64_t sample_cpu,sample_wait,sample_generation=1,observed_io,body_cpu_seen,body_wait_seen;
static int sample_rc;
static uint64_t event_body[8],event_outside[8];
static unsigned event_ops[8],empty_events;
int lift_audio_thread_sample(uint64_t *cpu,uint64_t *generation,uint64_t *wait){
 *cpu=sample_cpu;*generation=sample_generation;*wait=sample_wait;return sample_rc;
}

int me1_current_slot(void){return guest_slot;}
int clock_gettime(clockid_t id,struct timespec *t){(void)id;t->tv_sec=now/1000000000;t->tv_nsec=now%1000000000;return 0;}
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
int32_t __wrap_me1_audio_native_output(int32_t h,const void *p){now+=push_delay;sample_cpu+=push_delay/4;sample_wait+=push_delay/2;
 return __real_me1_audio_native_output(h,p);}
static uint64_t field(const char *s,const char *k){const char *p=strstr(s,k);assert(p);return strtoull(p+strlen(k),0,10);}
static void sink(void *ctx,const char *s){
 (void)ctx;lines++;
 if(strstr(s,"LIFT_AUDIO_TIMING ")){
  unsigned op=field(s,"op=")-1;assert(op<3);
  const char *keys[]={"outside_ns=","dispatch_ns=","lock_ns=","body_ns=","native_ns=","full_ns=","mutex_ns="};
  for(unsigned k=0;k<7;k++)measured[op][k]=field(s,keys[k]);
 }
 if(strstr(s,"LIFT_AUDIO_TIMING_DETAIL ") && field(s,"op=")==3){observed_io=field(s,"io_lock_ns=");body_cpu_seen=field(s,"body_cpu_ns=");body_wait_seen=field(s,"body_wait_ns=");}
 if(strstr(s,"LIFT_AUDIO_TIMING_EVENT ")){
  if(event_lines<8){event_body[event_lines]=field(s,"end_ns=")-field(s,"locked_ns=");event_outside[event_lines]=field(s,"outside_ns=");event_ops[event_lines]=field(s,"op=");}
  if(strstr(s,"kind=empty"))++empty_events;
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
 assert(argc==2);unsigned mode=atoi(argv[1]);assert(mode<=12);guest_slot=18;sample_cpu=sample_wait=1000;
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
 produce();
 if(mode==6){ /* exception flood: record8, drop remainder, no sink until poll */
  push_delay=30000000;
  for(unsigned i=0;i<20;i++){
   while(lift_audio_ring_count(&ring[1])){int16_t v[LIFT_AUDIO_SAMPLES];assert(lift_audio_ring_pop(&ring[1],v));}
   if(i==19)push_delay=90000000;
   produce();
  }
  // Outside at normal grain cadence must neither emit nor displace evidence.
  push_delay=0;
  for(unsigned i=0;i<20;i++){
   while(lift_audio_ring_count(&ring[1])){int16_t v[LIFT_AUDIO_SAMPLES];assert(lift_audio_ring_pop(&ring[1],v));}
   now+=22000000;produce();
  }
  for(unsigned i=0;i<6;i++)lift_audio_cadence_empty(0,now);
 }
 if(mode==7){ /* new guest owner and reopened port must not inherit outside gaps */
  guest_slot=4;now+=1000000000;produce();guest_slot=3;
  assert(!C("PortClose",port,0,0,0,0));now+=1000000000;
  assert(!C("PortOpen",255,256,512,0,0));memcpy(&port,guest+512,4);produce();
 }
 if(mode==8){now+=90000000;lift_audio_cadence_empty(0,now);}
 if(mode>=9){
  while(lift_audio_ring_count(&ring[1])){int16_t v[LIFT_AUDIO_SAMPLES];assert(lift_audio_ring_pop(&ring[1],v));}
  now+=60000000;sample_cpu+=15000000;sample_wait+=30000000;
  if(mode==10)++sample_generation;
  if(mode==11)sample_rc=-5;
  if(mode==12){sample_cpu=0;sample_wait=0;}
  // Directly inspect the actual public timing scope, not duplicate calculations.
  LiftAudioTiming probe;lift_audio_timing_dispatch_begin(&probe,port,1,0x5678);
  if(mode==9){assert(probe.outside_cpu_valid && probe.cpu_outside==15000000 && probe.wait_outside==30000000);}
  else assert(!probe.outside_cpu_valid);
  probe.entry=now;lift_audio_timing_locked(&probe);lift_audio_timing_hle_end(&probe);lift_audio_timing_dispatch_end(&probe);
 }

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
 if(mode==3){assert(body_cpu_seen==20000000 && body_wait_seen==40000000);}
 if(mode==6){
  assert(event_lines==6 && empty_events==4 && dropped>=20);
  unsigned push=0;uint64_t max=0;
  for(unsigned i=0;i<event_lines;i++)if(event_ops[i]==3){++push;if(event_body[i]>max)max=event_body[i];}
  assert(push==2 && max==90000000); // latest maximum survives first-arrival flood
 }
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
