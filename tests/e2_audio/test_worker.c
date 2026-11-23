#define _POSIX_C_SOURCE 200809L
#include <switch.h>
#include "lift_audio_sw2.h"
#include <assert.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
static AudioOutBuffer *fifo[8], *seen[4]; static unsigned wr,rd,played_nonzero,initial_silence,distinct;
static void sleep_ns(int64_t ns){struct timespec t={ns/1000000000,ns%1000000000};nanosleep(&t,NULL);}
void svcSleepThread(int64_t ns){sleep_ns(ns);} void me1_yield(void){}
Result audoutInitialize(void){return getenv("AUDIO_FAIL")?42:0;}void audoutExit(void){}
u32 audoutGetSampleRate(void){return 48000;}u32 audoutGetChannelCount(void){return 2;}int audoutGetPcmFormat(void){return PcmFormat_Int16;}
Result audoutStartAudioOut(void){return 0;}Result audoutStopAudioOut(void){return 0;}
Result audoutAppendAudioOutBuffer(AudioOutBuffer *b){unsigned i=0;while(i<distinct && seen[i]!=b)i++;if(i==distinct){assert(distinct<4);seen[distinct++]=b;}assert(wr-rd<8 && b->buffer && !((uintptr_t)b->buffer&4095) && b->data_size==4096);const int16_t *s=b->buffer;int nonzero=0;for(int i=0;i<2048;i++)nonzero |= s[i];if(wr<2){assert(!nonzero);initial_silence++;}if(nonzero)played_nonzero++;fifo[wr++%8]=b;return 0;}
Result audoutWaitPlayFinish(AudioOutBuffer **b,u32 *n,u64 timeout){assert(timeout==50000000ULL);sleep_ns(1000000);if(rd==wr)return KERNELRESULT(TimedOut);*b=fifo[rd++%8];*n=1;return 0;}
static void *run(void *p){Thread *t=p;t->fn(t->arg);return NULL;}
Result threadCreate(Thread *t,void (*fn)(void *),void *arg,void *stack,size_t size,int prio,int core){(void)stack;assert(size>=0x40000 && prio==0x2c && core==-2);t->fn=fn;t->arg=arg;return 0;}
Result threadStart(Thread *t){return pthread_create(&t->thread,NULL,run,t);}
Result threadWaitForExit(Thread *t){return pthread_join(t->thread,NULL);}void threadClose(Thread *t){(void)t;}
int main(void){int32_t v[8]={32768,32768,32768,32768,32768,32768,32768,32768};int16_t samples[256*2];for(unsigned i=0;i<512;i++)samples[i]=1000;
 int ok=lift_audio_open();if(getenv("AUDIO_FAIL")){assert(!ok);lift_audio_submit(samples,256,2,v);lift_audio_drain();puts("AUDIO_FALLBACK_PASS");return 0;}
 assert(ok);for(unsigned i=0;i<32;i++)lift_audio_submit(samples,256,2,v);lift_audio_drain();assert(initial_silence==2 && played_nonzero>0 && distinct==4);puts("AUDIO_WORKER_PASS");return 0;}
