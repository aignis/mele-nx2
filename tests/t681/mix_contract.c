/* Real Audio3d bed mixer -> native AudioOut -> production Switch worker.
 * Only the device and thread clock are replaced, with in-flight ownership checks. */
#define T681_EXTERNAL_DEVICE

#include "../t64/fifo_probe.c"


#include "lift_hle_io.h"
#include <stdlib.h>
static int16_t expected[2048];
static int test_mode;
Result audoutAppendAudioOutBuffer(AudioOutBuffer *b){
 for(unsigned i=rd;i<wr;i++)assert(queue[i]!=b && queue[i]->buffer!=b->buffer);
 assert(wr<16);queue[wr]=b;memcpy(snapshots[wr],b->buffer,4096);
 if(wr>=2 && pcm<2){
  int16_t *s=b->buffer;
  for(unsigned i=0;i<2048;i++)assert(s[i]==(pcm?0:expected[i]));
  pcm++;
 }
 wr++;return 0;
}
static _Alignas(8) uint8_t guest[32768];
static uint32_t call(const char *n,uint64_t x,uint64_t y,uint64_t z,uint64_t w,uint64_t v,uint64_t t){
 uint64_t a[38]={0},r=~0ull;a[5]=x;a[4]=y;a[3]=z;a[2]=w;a[10]=v;a[11]=t;
 assert(me1_io_hle(n,a,guest,sizeof guest,&r));return r;
}
#define A(n,x,y,z,w,v,t) call("sceAudioOut" n,x,y,z,w,v,t)
#define C(n,x,y,z,w,v) call("sceAudio3d" n,x,y,z,w,v,0)
int main(int argc,char **argv){
 assert(argc==2);test_mode=atoi(argv[1]);assert(test_mode>=0 && test_mode<=3);
 assert(!A("Init",0,0,0,0,0,0));
 uint32_t h=A("Open",0,0,0,1024,48000,1);assert(h==0x20000000);
 for(unsigned i=0;i<2048;i++){
  /* Continuous triangle with exact period 256 frames, stereo opposition. */
  int16_t a=(int16_t)(((i/2)%256<128?(i/2)%128:127-(i/2)%128)*128-8192);
  if(i&1)a=-a;
  int16_t b=test_mode==0?0:test_mode==1?-a:test_mode==2?a:(a<0?-30000:30000);
  memcpy(guest+4096+2*i,&a,2);memcpy(guest+12288+2*i,&b,2);
  /* Audio3d converts S16 via float to S16 with multiplier 32767. */
  int mix=(int)a+(int16_t)((float)b/32768.0f*32767.0f);
  expected[i]=mix>32767?32767:mix<-32768?-32768:mix;
 }
 assert(A("Output",h,4096,0,0,0,0)==1024);
 assert(!C("Initialize",0,0,0,0,0));
 assert(!C("GetDefaultOpenParameters",256,0,0,0,0));
 uint32_t grain=1024;memcpy(guest+264,&grain,4);
 assert(!C("PortOpen",255,256,512,0,0));uint32_t port;memcpy(&port,guest+512,4);
 for(unsigned i=0;i<2;i++){
  assert(!C("BedWrite",port,2,0,12288,1024));
  assert(!C("PortAdvance",port,0,0,0,0));
 }
 assert(!C("PortPush",port,1,0,0,0));
 memset(guest+4096,0,4096);memset(guest+12288,0,4096);
 audio_worker(NULL);assert(pcm==2);
 assert(played[0]==4 && played[1]==4); /* acknowledge both mixed timelines */
 AudioDiagSnapshot d;lift_audio_diag_snapshot(&d);
 assert(d.port[0].count[AD_ACCEPTED]==1024 && d.port[1].count[AD_ACCEPTED]==1024);
 assert(d.backend[AB_POP_FRAMES]==1024 && !d.backend[AB_ERRORS]);
 assert(!C("PortClose",port,0,0,0,0));assert(!A("Close",h,0,0,0,0,0));
 assert(!C("Terminate",0,0,0,0,0));
 lift_audio_test_shutdown();
 puts("T681_REAL_AUDIO3D_PCM_MIX_CONTINUITY_CLIP_COPY_PASS");
}
