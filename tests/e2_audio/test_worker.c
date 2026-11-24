#define _POSIX_C_SOURCE 200809L
#include <switch.h>
#include "lift_audio_sw2.h"
#include "lift_audio_diag.h"
#ifdef AUDIO_DIAG_HLE_TEST
#include "lift_hle_io.h"
#endif
#include <assert.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
#define PRODUCERS 2
#define GRAINS 80
static AudioOutBuffer *fifo[8], *seen[4];
static unsigned wr,rd,initial_silence,distinct,zero_count;
static unsigned captured[PRODUCERS][GRAINS], produced[PRODUCERS], next_sequence[PRODUCERS];
static void sleep_ns(int64_t ns){struct timespec t={ns/1000000000,ns%1000000000};nanosleep(&t,NULL);}
void svcSleepThread(int64_t ns){sleep_ns(ns);} void me1_yield(void){}
int mutexTryLock(Mutex *m){return !__atomic_exchange_n(&m->locked,1,__ATOMIC_ACQUIRE);}
void mutexUnlock(Mutex *m){assert(__atomic_load_n(&m->locked,__ATOMIC_RELAXED));__atomic_store_n(&m->locked,0,__ATOMIC_RELEASE);}
static int init_gate_open,init_entered;
Result audoutInitialize(void){if(getenv("AUDIO_OPEN_RACE")){__atomic_store_n(&init_entered,1,__ATOMIC_RELEASE);while(!__atomic_load_n(&init_gate_open,__ATOMIC_ACQUIRE))sleep_ns(1000000);}return getenv("AUDIO_FAIL")?42:0;}void audoutExit(void){}
u32 audoutGetSampleRate(void){return 48000;}u32 audoutGetChannelCount(void){return 2;}int audoutGetPcmFormat(void){return PcmFormat_Int16;}
Result audoutStartAudioOut(void){return 0;}Result audoutStopAudioOut(void){return 0;}
Result audoutAppendAudioOutBuffer(AudioOutBuffer *b){
 if(getenv("AUDIO_APPEND_FAIL"))return 77;
 unsigned i=0;while(i<distinct && seen[i]!=b)i++;if(i==distinct){assert(distinct<4);seen[distinct++]=b;}
 assert(wr-rd<8 && b->buffer && !((uintptr_t)b->buffer&4095) && b->data_size==4096);
 const int16_t *s=b->buffer;
 for(unsigned grain=0;grain<4;grain++) {
  int sample=s[grain*512];for(unsigned j=0;j<512;j++)assert(s[grain*512+j]==sample);
  if(sample){unsigned producer=(unsigned)(sample-1000)/1000, sequence=(unsigned)(sample-1000)%1000;assert(producer<PRODUCERS && sequence<GRAINS); assert(sequence==next_sequence[producer]++);__atomic_add_fetch(&captured[producer][sequence],1,__ATOMIC_RELEASE);}
  if(wr<2)assert(!sample);
 }
 if(wr<2)initial_silence++;
 fifo[wr++%8]=b;return 0;
}
Result audoutWaitPlayFinish(AudioOutBuffer **b,u32 *n,u64 timeout){
 assert(timeout==50000000ULL);sleep_ns(1000000);
 if(getenv("AUDIO_STOP_BLOCKED") || zero_count<20){zero_count++;*b=NULL;*n=0;return 0;}
 if(rd==wr)return KERNELRESULT(TimedOut);
 *b=fifo[rd++%8];*n=1;return 0;
}
static void *run(void *p){Thread *t=p;t->fn(t->arg);return NULL;}
Result threadCreate(Thread *t,void (*fn)(void *),void *arg,void *stack,size_t size,int prio,int core){(void)stack;assert(size>=0x40000 && prio==0x2c && core==-2);t->fn=fn;t->arg=arg;return 0;}
Result threadStart(Thread *t){return pthread_create(&t->thread,NULL,run,t);}
Result threadWaitForExit(Thread *t){return pthread_join(t->thread,NULL);}void threadClose(Thread *t){(void)t;}
static void *producer(void *arg){unsigned id=(unsigned)(uintptr_t)arg;int32_t v[8]={32768,32768,32768,32768,32768,32768,32768,32768};int16_t samples[512];
 for(unsigned i=0;i<GRAINS;i++){for(unsigned j=0;j<512;j++)samples[j]=(int16_t)(1000+id*1000+i);lift_audio_submit(samples,256,1,v);__atomic_add_fetch(&produced[id],1,__ATOMIC_RELEASE);}return NULL;}
extern void lift_audio_test_shutdown(void);
#ifdef AUDIO_DIAG_HLE_TEST
static uint64_t hle(const char *name,uint8_t *mem,uint64_t x,uint64_t y,uint64_t z,uint64_t q,uint64_t hz,uint64_t fmt) {
 uint64_t a[38]={0},r=0x1234;a[5]=x;a[4]=y;a[3]=z;a[2]=q;a[10]=hz;a[11]=fmt;assert(me1_io_hle(name,a,mem,65536,&r));return r;
}
static int hle_scenario(void) {
 uint8_t mem[65536]={0};me1_io_reset();hle("sceAudioOutInit",mem,0,0,0,0,0,0);
 uint64_t h=hle("sceAudioOutOpen",mem,0,0,0,256,48000,1);assert(h==0x20000000u);
 assert(hle("sceAudioOutOutput",mem,h,0x1000,0,0,0,0)==256);AudioDiagSnapshot d;lift_audio_diag_snapshot(&d);
 assert(d.port[0].count[AD_OFFERED]==256);
 if(getenv("AUDIO_FAIL")) {assert(d.port[0].count[AD_OPEN_FALLBACK]==1 && d.port[0].count[AD_ACCEPTED]==0 && d.port[0].count[AD_DROP_BACKEND]==256 && d.backend[AB_ERRORS]==1);puts("AUDIO_DIAG_REAL_HLE_BACKEND_FALLBACK_PASS");}
 else {
  assert(d.port[0].count[AD_ACCEPTED]==256 && d.port[0].count[AD_INPUT_NONZERO]==0 && d.port[0].count[AD_CONVERTED_NONZERO]==0);
  for(unsigned i=0;i<512;i++)((int16_t *)(void *)(mem+0x1000))[i]=1000;
  hle("sceAudioOutOutput",mem,h,0x1000,0,0,0,0);lift_audio_diag_snapshot(&d);
  assert(d.port[0].count[AD_ACCEPTED]==512 && d.port[0].count[AD_INPUT_NONZERO]==1 && d.port[0].count[AD_CONVERTED_NONZERO]==1);
  uint64_t bad=hle("sceAudioOutOpen",mem,0,0,0,256,44100,1);hle("sceAudioOutOutput",mem,bad,0x1000,0,0,0,0);lift_audio_diag_snapshot(&d);
  assert(d.port[1].count[AD_DROP_FREQ]==256 && d.port[1].count[AD_ACCEPTED]==0);
  puts("AUDIO_DIAG_REAL_HLE_SILENCE_SIGNAL_DISCARD_PASS");
 }
 lift_audio_test_shutdown();return 0;
}
#endif
static int open_rc[2],open_done[2];
static void *opener(void *p){unsigned i=(unsigned)(uintptr_t)p;open_rc[i]=lift_audio_open();__atomic_store_n(&open_done[i],1,__ATOMIC_RELEASE);return NULL;}
/* Two opens while the first is stopped inside initialization: the second must not return
 * before the device state is final, and must report the same outcome; Output from the
 * second opener then reaches the device. With AUDIO_FAIL both report unavailable. */
static int open_race(void){pthread_t a,b;int32_t v[8]={32768,32768,32768,32768,32768,32768,32768,32768};int16_t samples[512];
 assert(!pthread_create(&a,NULL,opener,(void*)0));while(!__atomic_load_n(&init_entered,__ATOMIC_ACQUIRE))sleep_ns(100000);
 assert(!pthread_create(&b,NULL,opener,(void*)1));sleep_ns(50000000);
 assert(!__atomic_load_n(&open_done[0],__ATOMIC_ACQUIRE) && !__atomic_load_n(&open_done[1],__ATOMIC_ACQUIRE));
 __atomic_store_n(&init_gate_open,1,__ATOMIC_RELEASE);assert(!pthread_join(a,NULL));assert(!pthread_join(b,NULL));
 if(getenv("AUDIO_FAIL")){assert(!open_rc[0] && !open_rc[1]);puts("AUDIO_OPEN_RACE_FAIL_PASS");return 0;}
 assert(open_rc[0]==1 && open_rc[1]==1);
 for(unsigned j=0;j<512;j++){samples[j]=1000;}
 lift_audio_submit(samples,256,1,v);lift_audio_drain();
 assert(captured[0][0]==1);lift_audio_test_shutdown();puts("AUDIO_OPEN_RACE_PASS");return 0;}
int main(void){
 if(getenv("AUDIO_OPEN_RACE"))return open_race();
#ifdef AUDIO_DIAG_HLE_TEST
 return hle_scenario();
#endif
 int16_t samples[512]={0};int32_t v[8]={32768,32768,32768,32768,32768,32768,32768,32768};
 int ok=lift_audio_open();if(getenv("AUDIO_FAIL")){assert(!ok);lift_audio_submit(samples,256,1,v);lift_audio_drain();AudioDiagSnapshot d;lift_audio_diag_snapshot(&d);assert((int32_t)d.state==-1 && d.backend[AB_ERRORS]==1 && d.last_error==42 && d.port[AUDIO_DIAG_OTHER].count[AD_DROP_BACKEND]==256 && d.port[AUDIO_DIAG_OTHER].count[AD_ACCEPTED]==0);puts("AUDIO_DIAG_REAL_BACKEND_FAILURE_PASS");puts("AUDIO_FALLBACK_PASS");return 0;}
 assert(ok);
 if(getenv("AUDIO_APPEND_FAIL")) {AudioDiagSnapshot d;for(unsigned i=0;i<2000;i++){lift_audio_diag_snapshot(&d);if((int32_t)d.state==-1)break;sleep_ns(1000000);}assert((int32_t)d.state==-1 && d.last_error==77 && d.last_error_site==5 && d.backend[AB_ERRORS]==1);lift_audio_submit(samples,256,1,v);lift_audio_diag_snapshot(&d);assert(d.port[AUDIO_DIAG_OTHER].count[AD_DROP_BACKEND]==256 && d.port[AUDIO_DIAG_OTHER].count[AD_ACCEPTED]==0);lift_audio_test_shutdown();puts("AUDIO_DIAG_WORKER_APPEND_FAILURE_PASS");return 0;}
 if(getenv("AUDIO_BURST")) {
  sleep_ns(50000000);
  for(unsigned i=0;i<3;i++) { for(unsigned j=0;j<512;j++) samples[j]=1000+i; lift_audio_submit(samples,256,1,v); }
  sleep_ns(50000000); for(unsigned i=0;i<3;i++) assert(__atomic_load_n(&captured[0][i],__ATOMIC_ACQUIRE)==0);
  for(unsigned j=0;j<512;j++) { samples[j]=1003; } lift_audio_submit(samples,256,1,v); sleep_ns(50000000);
  for(unsigned i=0;i<4;i++) assert(__atomic_load_n(&captured[0][i],__ATOMIC_ACQUIRE)==1);
  for(unsigned i=4;i<6;i++) { for(unsigned j=0;j<512;j++) samples[j]=1000+i; lift_audio_submit(samples,256,1,v); }
  sleep_ns(50000000); for(unsigned i=4;i<6;i++) assert(__atomic_load_n(&captured[0][i],__ATOMIC_ACQUIRE)==0);
  lift_audio_drain(); for(unsigned i=0;i<6;i++) assert(__atomic_load_n(&captured[0][i],__ATOMIC_ACQUIRE)==1);
  lift_audio_test_shutdown(); AudioDiagSnapshot d;lift_audio_diag_snapshot(&d);assert(d.backend[AB_UNDERRUN]>0 && d.backend[AB_REBUFFER]>1 && d.backend[AB_RESUME]>0 && d.backend[AB_APPEND_NONZERO]>0);puts("AUDIO_DIAG_REBUFFER_PASS");puts("AUDIO_REBUFFER_PASS"); return 0;
 }
 pthread_t t[PRODUCERS];for(unsigned i=0;i<PRODUCERS;i++)assert(!pthread_create(&t[i],NULL,producer,(void *)(uintptr_t)i));
 if(getenv("AUDIO_STOP_BLOCKED")){sleep_ns(100000000);unsigned total=0;for(unsigned i=0;i<PRODUCERS;i++)total+=__atomic_load_n(&produced[i],__ATOMIC_ACQUIRE);assert(total<PRODUCERS*GRAINS);lift_audio_test_shutdown();for(unsigned i=0;i<PRODUCERS;i++)assert(!pthread_join(t[i],NULL));puts("AUDIO_BLOCKED_SHUTDOWN_PASS");return 0;}
 for(unsigned i=0;i<PRODUCERS;i++){assert(!pthread_join(t[i],NULL));}
 lift_audio_drain();
 assert(zero_count>=20 && initial_silence==2 && distinct==4);
 for(unsigned i=0;i<PRODUCERS;i++)for(unsigned j=0;j<GRAINS;j++)assert(captured[i][j]==1);
 lift_audio_test_shutdown();AudioDiagSnapshot d;lift_audio_diag_snapshot(&d);assert(d.port[AUDIO_DIAG_OTHER].count[AD_ACCEPTED]==PRODUCERS*GRAINS*256 && d.port[AUDIO_DIAG_OTHER].count[AD_INPUT_NONZERO]==PRODUCERS*GRAINS && d.backend[AB_POP_FRAMES]==PRODUCERS*GRAINS*256);puts("AUDIO_DIAG_CONCURRENT_COUNTS_PASS");puts("AUDIO_CONCURRENT_ZERO_RETRY_PASS");return 0;}
