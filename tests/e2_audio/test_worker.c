#define _POSIX_C_SOURCE 200809L
#include <switch.h>
#include "lift_audio_sw2.h"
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
Result audoutInitialize(void){return getenv("AUDIO_FAIL")?42:0;}void audoutExit(void){}
u32 audoutGetSampleRate(void){return 48000;}u32 audoutGetChannelCount(void){return 2;}int audoutGetPcmFormat(void){return PcmFormat_Int16;}
Result audoutStartAudioOut(void){return 0;}Result audoutStopAudioOut(void){return 0;}
Result audoutAppendAudioOutBuffer(AudioOutBuffer *b){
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
int main(void){int16_t samples[512]={0};int32_t v[8]={32768,32768,32768,32768,32768,32768,32768,32768};
 int ok=lift_audio_open();if(getenv("AUDIO_FAIL")){assert(!ok);lift_audio_submit(samples,256,1,v);lift_audio_drain();puts("AUDIO_FALLBACK_PASS");return 0;}
 assert(ok);
 if(getenv("AUDIO_BURST")) {
  sleep_ns(50000000);
  for(unsigned i=0;i<3;i++) { for(unsigned j=0;j<512;j++) samples[j]=1000+i; lift_audio_submit(samples,256,1,v); }
  sleep_ns(50000000); for(unsigned i=0;i<3;i++) assert(__atomic_load_n(&captured[0][i],__ATOMIC_ACQUIRE)==0);
  for(unsigned j=0;j<512;j++) { samples[j]=1003; } lift_audio_submit(samples,256,1,v); sleep_ns(50000000);
  for(unsigned i=0;i<4;i++) assert(__atomic_load_n(&captured[0][i],__ATOMIC_ACQUIRE)==1);
  for(unsigned i=4;i<6;i++) { for(unsigned j=0;j<512;j++) samples[j]=1000+i; lift_audio_submit(samples,256,1,v); }
  sleep_ns(50000000); for(unsigned i=4;i<6;i++) assert(__atomic_load_n(&captured[0][i],__ATOMIC_ACQUIRE)==0);
  lift_audio_drain(); for(unsigned i=0;i<6;i++) assert(__atomic_load_n(&captured[0][i],__ATOMIC_ACQUIRE)==1);
  lift_audio_test_shutdown(); puts("AUDIO_REBUFFER_PASS"); return 0;
 }
 pthread_t t[PRODUCERS];for(unsigned i=0;i<PRODUCERS;i++)assert(!pthread_create(&t[i],NULL,producer,(void *)(uintptr_t)i));
 if(getenv("AUDIO_STOP_BLOCKED")){sleep_ns(100000000);unsigned total=0;for(unsigned i=0;i<PRODUCERS;i++)total+=__atomic_load_n(&produced[i],__ATOMIC_ACQUIRE);assert(total<PRODUCERS*GRAINS);lift_audio_test_shutdown();for(unsigned i=0;i<PRODUCERS;i++)assert(!pthread_join(t[i],NULL));puts("AUDIO_BLOCKED_SHUTDOWN_PASS");return 0;}
 for(unsigned i=0;i<PRODUCERS;i++){assert(!pthread_join(t[i],NULL));}
 lift_audio_drain();
 assert(zero_count>=20 && initial_silence==2 && distinct==4);
 for(unsigned i=0;i<PRODUCERS;i++)for(unsigned j=0;j<GRAINS;j++)assert(captured[i][j]==1);
 lift_audio_test_shutdown();puts("AUDIO_CONCURRENT_ZERO_RETRY_PASS");return 0;}
