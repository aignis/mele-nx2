/* Exercise the production submit/conversion/worker, including buffer ownership.
 * This is a negative diagnostic: concatenation is observed, not accepted as mixing. */
#include <assert.h>
#include <stdio.h>
#include <string.h>
#include AUDIO_BACKEND_SOURCE
static AudioOutBuffer *queue[16];
static int16_t snapshots[16][2048];
static unsigned wr,rd,pcm;
void lift_2c0_bind(const char *n,int g){(void)n;(void)g;}
void svcSleepThread(int64_t ns){(void)ns;assert(0 && "unexpected producer stall");}
void me1_yield(void){}
int mutexTryLock(Mutex *m){assert(!m->locked);m->locked=1;return 1;}
void mutexUnlock(Mutex *m){assert(m->locked);m->locked=0;}
Result audoutInitialize(void){return 0;} void audoutExit(void){}
u32 audoutGetSampleRate(void){return 48000;} u32 audoutGetChannelCount(void){return 2;}
int audoutGetPcmFormat(void){return PcmFormat_Int16;}
Result audoutStartAudioOut(void){return 0;} Result audoutStopAudioOut(void){return 0;}
Result threadCreate(Thread *t,void (*f)(void*),void *a,void *s,size_t z,int p,int c){(void)t;(void)f;(void)a;(void)s;(void)z;(void)p;(void)c;return 0;}
Result threadStart(Thread *t){(void)t;return 0;}
Result threadWaitForExit(Thread *t){(void)t;return 0;} void threadClose(Thread *t){(void)t;}
#ifndef T681_EXTERNAL_DEVICE
Result audoutAppendAudioOutBuffer(AudioOutBuffer *b){
 for(unsigned i=rd;i<wr;i++)assert(queue[i]!=b && queue[i]->buffer!=b->buffer);
 assert(wr<16);queue[wr]=b;memcpy(snapshots[wr],b->buffer,4096);
 if(wr>=2 && pcm<2){
  int16_t *s=b->buffer;
  for(unsigned i=0;i<2048;i++) assert(s[i]==(pcm?0:8000));
  pcm++;
 }
 wr++;return 0;
}
#endif
Result audoutWaitPlayFinish(AudioOutBuffer **b,u32 *n,u64 ns){
 assert(ns==50000000 && rd<wr);
 for(unsigned i=rd;i<wr;i++)assert(!memcmp(queue[i]->buffer,snapshots[i],4096));
 *b=queue[rd++];*n=1;
 if(pcm==2)__atomic_store_n(&stop_requested,1,__ATOMIC_RELEASE);
 return 0;
}
#ifndef T681_EXTERNAL_DEVICE
int main(void){
 assert(lift_audio_open());
 int16_t signal[2048],silence[2048]={0};
 int32_t v[8]={32768,32768,32768,32768,32768,32768,32768,32768};
 for(unsigned i=0;i<2048;i++)signal[i]=8000;
 assert(lift_audio_submit_checked_port(0,signal,1024,1,v)==1024);
 assert(lift_audio_submit_checked_port(1,silence,1024,1,v)==1024);
 memset(signal,0,sizeof signal); /* producer may immediately reuse/free its input */
 audio_worker(NULL);assert(pcm==2);
 lift_audio_test_shutdown();
 AudioDiagSnapshot d;lift_audio_diag_snapshot(&d);
#ifdef EXPECT_MIX
 assert(d.backend[AB_POP_FRAMES]==1024);
 puts("T681_MIX_8000_PLUS_SILENCE_1024_FRAMES_PASS");
#else
 assert(d.backend[AB_POP_FRAMES]==2048);
 puts("T64_OBSERVED_FIFO_8000_THEN_ZERO_2048_FRAMES_INSTEAD_OF_MIXED_1024");
#endif
 puts("T64_BUFFER_COPY_AND_INFLIGHT_IMMUTABILITY_PASS"); return 0;
}

#endif
