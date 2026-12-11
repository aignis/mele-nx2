#define _POSIX_C_SOURCE 200809L
#include "lift_audio_core.h"
#include <assert.h>
#include <pthread.h>
#include <stdint.h>
#include <stdio.h>
#include <time.h>
#define COUNT 240
static LiftAudioRing ring;
static void pause_ns(long n){struct timespec t={0,n};nanosleep(&t,0);}
static void *producer(void *unused){(void)unused;for(int i=0;i<COUNT;i++){int16_t b[LIFT_AUDIO_SAMPLES];for(unsigned j=0;j<LIFT_AUDIO_SAMPLES;j++)b[j]=(int16_t)i;while(!lift_audio_ring_push(&ring,b))pause_ns(100000);}return 0;}
static void *consumer(void *unused){(void)unused;for(int i=0;i<COUNT;i++){int16_t b[LIFT_AUDIO_SAMPLES];while(!lift_audio_ring_pop(&ring,b))pause_ns(100000);for(unsigned j=0;j<LIFT_AUDIO_SAMPLES;j++)assert(b[j]==i);pause_ns(5333333);}return 0;}
static double now(void){struct timespec t;clock_gettime(CLOCK_MONOTONIC,&t);return t.tv_sec+t.tv_nsec/1e9;}
int main(void){int32_t v[8]={32768,32768,32768,32768,32768,32768,32768,32768};int16_t in[8]={1000,2000,10000,32000,1000,2000,3000,4000},out[2];
 lift_audio_convert(out,in,1,2,v);assert(out[0]==3491 && out[1]==4265);
 for(int i=0;i<8;i++){in[i]=32767;}lift_audio_convert(out,in,1,2,v);assert(out[0]==32767 && out[1]==32767);
 for(int i=0;i<8;i++){in[i]=-32768;}lift_audio_convert(out,in,1,2,v);assert(out[0]==-32768 && out[1]==-32768);
 int16_t stereo[2]={20000,-30000};v[0]=16384;v[1]=40000;lift_audio_convert(out,stereo,1,1,v);assert(out[0]==10000 && out[1]==-30000);
 v[0]=-1;v[1]=0;lift_audio_convert(out,stereo,1,1,v);assert(out[0]==0 && out[1]==0);
 for(int i=0;i<8;i++)v[i]=32768;
 int16_t mono16=12345; lift_audio_convert(out,&mono16,1,0,v); assert(out[0]==12345 && out[1]==12345);
 for(int i=0;i<8;i++) { in[i]=0; } in[2]=32767; lift_audio_convert(out,in,1,6,v); assert(out[0]==7423 && out[1]==7423);
 float f[8]; for(int i=0;i<8;i++) f[i]=0.5f; lift_audio_convert(out,f,1,5,v); assert(out[0]>16000 && out[0]<=16384 && out[1]==out[0]);
 for(int i=0;i<8;i++) { f[i]=0; } f[2]=1; lift_audio_convert(out,f,1,7,v); assert(out[0]==7423 && out[1]==7423);
 float mono=-0.5f; lift_audio_convert(out,&mono,1,3,v); assert(out[0]==-16384 && out[1]==-16384);
 float special[2]={0.0f/0.0f,2.0f}; lift_audio_convert(out,special,1,4,v); assert(out[0]==0 && out[1]==32767);
 /* Standard swaps side/back pairs, which have equal coefficients per side:
    L = FL + k*(FC + ch4 + ch6), R = FR + k*(FC + ch5 + ch7).
    Apply each input channel's own volume before that sum. */
 int32_t unequal[8]={32768,32768,32768,32768,8192,16384,24576,32768};
 for(unsigned ch=4;ch<8;ch++) {
  int16_t si[8]={0}, legacy[2], std[2]; float sf[8]={0}; si[ch]=16384; sf[ch]=0.5f;
  int expected=(int)((23170LL*((int64_t)16384*unequal[ch]/32768))/102278);
  lift_audio_convert(legacy,si,1,2,unequal); lift_audio_convert(std,si,1,6,unequal);
  assert(legacy[0]==std[0] && legacy[1]==std[1]);
  assert(std[ch%2]==expected && std[1-ch%2]==0);
  lift_audio_convert(legacy,sf,1,5,unequal); lift_audio_convert(std,sf,1,7,unequal);
  assert(legacy[0]==std[0] && legacy[1]==std[1]);
  assert(std[ch%2]==expected && std[1-ch%2]==0);
 }
 puts("AUDIO_STD_IMPULSES_PASS");
 pthread_t p,c;double start=now();assert(!pthread_create(&p,0,producer,0));assert(!pthread_create(&c,0,consumer,0));assert(!pthread_join(p,0));assert(!pthread_join(c,0));double ms=(now()-start)*1000.0/COUNT;assert(ms>=4.8 && ms<=5.8667);assert(lift_audio_ring_produced(&ring)==COUNT);printf("AUDIO_CORE_PASS grain_ms=%.3f\n",ms);return 0;}
