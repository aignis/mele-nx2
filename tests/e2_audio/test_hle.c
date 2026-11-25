#include "lift_hle_io.h"
#include "lift_audio_core.h"
#include "lift_audio_diag.h"
#include <assert.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
static int backend_fail;
static int16_t converted[512]; static unsigned opened,submitted,drained,last_channels,last_frames; static int32_t last_volume[8];
int lift_audio_open(void){opened++;return !backend_fail;}
void lift_audio_submit(const void *p,unsigned n,unsigned c,const int32_t v[8]){assert(p);lift_audio_convert(converted,p,n,c,v);submitted++;last_frames=n;last_channels=c;memcpy(last_volume,v,sizeof last_volume);}
void lift_audio_submit_port(unsigned port,const void *p,unsigned n,unsigned c,const int32_t v[8]) {
 if(backend_fail){lift_audio_diag_add(port,AD_DROP_BACKEND,n);return;}
 lift_audio_submit(p,n,c,v);lift_audio_diag_block(port,p,n,c,converted);lift_audio_diag_add(port,AD_ACCEPTED,n);
}
void lift_audio_drain(void){drained++;}
static uint64_t call(const char *name,uint8_t *mem,uint64_t a0,uint64_t a1,uint64_t a2,uint64_t a3,uint64_t a4,uint64_t a5){uint64_t a[38]={0},ret=0;a[5]=a0;a[4]=a1;a[3]=a2;a[2]=a3;a[10]=a4;a[11]=a5;assert(me1_io_hle(name,a,mem,65536,&ret));return ret;}
static uint32_t pad_mask;
static int sample(Me1PadSample *s){me1_pad_neutral(s);s->buttons=pad_mask;return 1;}
int main(void){uint8_t mem[65536]={0};me1_io_reset();me1_io_set_pad_sampler(sample);
 call("scePadInit",mem,0,0,0,0,0,0);call("scePadOpen",mem,0x10000001,0,0,0,0,0);
 uint32_t masks[]={0,0x4010,0x4010,0,0x2040,0};
 for(unsigned i=0;i<6;i++){pad_mask=masks[i];assert(call("scePadRead",mem,1,0x100,1,0,0,0)==1);uint32_t got;memcpy(&got,mem+0x100,4);assert(got==pad_mask);}
 AudioDiagSnapshot pad;lift_audio_diag_snapshot(&pad);assert(pad.pad_samples==6 && pad.pad_presses==2 && pad.pad_buttons==0);
 puts("T220_PAD_HLE_HELD_AND_RELEASE_PASS");
 assert(call("sceAudioOutInit",mem,0,0,0,0,0,0)==0);
 uint64_t h=call("sceAudioOutOpen",mem,0,0,0,256,48000,2);assert(opened==1);
 int32_t vol=16384;memcpy(mem+0x100,&vol,4);assert(call("sceAudioOutSetVolume",mem,h,3,0x100,0,0,0)==0);
 assert(call("sceAudioOutOutput",mem,h,0x1000,0,0,0,0)==256);assert(submitted==1 && last_channels==2 && last_frames==256 && last_volume[0]==16384 && last_volume[1]==16384 && last_volume[2]==32768);
 assert(call("sceAudioOutOutput",mem,h,65535,0,0,0,0)==ME1_AUDIO_ERROR_INVALID_POINTER);
 assert(call("sceAudioOutOutput",mem,h,0,0,0,0,0)==0 && drained==1);
 uint64_t ptr=0x2000;memcpy(mem+0x300,&h,8);memcpy(mem+0x308,&ptr,8);assert(call("sceAudioOutOutputs",mem,0x300,1,0,0,0,0)==256 && submitted==2);
 uint64_t h2=call("sceAudioOutOpen",mem,0,0,0,256,48000,1);assert(opened==2);assert(call("sceAudioOutOutput",mem,h2,0x4000,0,0,0,0)==256 && submitted==3 && last_channels==1);
 for(unsigned fmt=3;fmt<=7;fmt++) { if(fmt==6) continue; unsigned ch=lift_audio_channels(fmt); float *f=(float *)(void *)(mem+0x5000); for(unsigned i=0;i<256*ch;i++) f[i]=0.5f; uint64_t x=call("sceAudioOutOpen",mem,0,0,0,256,48000,fmt); assert(call("sceAudioOutOutput",mem,x,0x5000,0,0,0,0)==256); assert(last_channels==fmt && converted[0]>16000 && converted[0]<=16384 && converted[1]==converted[0]); assert(call("sceAudioOutClose",mem,x,0,0,0,0,0)==0); }
 /* Real HLE routing: silence, signal, invalid format/rate/length, backend fallback. */
 uint64_t x=call("sceAudioOutOpen",mem,0,0,0,256,48000,1);unsigned xs=(unsigned)x&65535u;
 AudioDiagSnapshot before,after;lift_audio_diag_snapshot(&before);
 memset(mem+0x5000,0,1024);call("sceAudioOutOutput",mem,x,0x5000,0,0,0,0);lift_audio_diag_snapshot(&after);
 assert(after.port[xs].count[AD_ACCEPTED]==before.port[xs].count[AD_ACCEPTED]+256 && after.port[xs].count[AD_INPUT_NONZERO]==before.port[xs].count[AD_INPUT_NONZERO] && after.port[xs].count[AD_CONVERTED_NONZERO]==before.port[xs].count[AD_CONVERTED_NONZERO]);
 assert(after.port[xs].format==1 && after.port[xs].frequency==48000 && after.port[xs].frames==256);
 before=after;
 unsigned long long nz=before.port[xs].count[AD_INPUT_NONZERO];
 for(unsigned i=0;i<512;i++)((int16_t *)(void *)(mem+0x5000))[i]=500;
 call("sceAudioOutOutput",mem,x,0x5000,0,0,0,0);lift_audio_diag_snapshot(&after);
 assert(after.port[xs].count[AD_INPUT_NONZERO]==nz+1 && after.port[xs].count[AD_ACCEPTED]==before.port[xs].count[AD_ACCEPTED]+256);
 for(unsigned mode=0;mode<3;mode++) {
  unsigned len=mode==1?128:256,freq=mode==0?44100:48000,fmt=mode==2?8:1;
  uint64_t y=call("sceAudioOutOpen",mem,0,0,0,len,freq,fmt);unsigned ys=(unsigned)y&65535u;
  lift_audio_diag_snapshot(&before);assert(call("sceAudioOutOutput",mem,y,0x5000,0,0,0,0)==len);lift_audio_diag_snapshot(&after);
  enum AudioDiagCounter k=mode==0?AD_DROP_FREQ:mode==1?AD_DROP_LEN:AD_DROP_FORMAT;
  assert(after.port[ys].count[k]==before.port[ys].count[k]+len && after.port[ys].count[AD_ACCEPTED]==before.port[ys].count[AD_ACCEPTED]);
  call("sceAudioOutClose",mem,y,0,0,0,0,0);
 }
 backend_fail=1;uint64_t y=call("sceAudioOutOpen",mem,0,0,0,256,48000,1);unsigned ys=(unsigned)y&65535u;
 lift_audio_diag_snapshot(&before);assert(call("sceAudioOutOutput",mem,y,0x5000,0,0,0,0)==256);lift_audio_diag_snapshot(&after);
 assert(after.port[ys].count[AD_DROP_BACKEND]==before.port[ys].count[AD_DROP_BACKEND]+256 && after.port[ys].count[AD_ACCEPTED]==before.port[ys].count[AD_ACCEPTED] && after.port[ys].count[AD_OPEN_FALLBACK]>0);
 uint64_t args[38]={0},ret=0x1234;assert(!me1_io_hle("sceAudio3dPortPush",args,mem,sizeof mem,&ret) && ret==0x1234);assert(!me1_io_hle("sceAudio3dPortPush",args,mem,sizeof mem,&ret));
 lift_audio_diag_snapshot(&after);assert(after.audio3d[7]==2);
 lift_audio_diag_snapshot(&before);assert(call("sceAudioOutOutputs",mem,0x20000000u,1,0,0,0,0)==ME1_AUDIO_ERROR_INVALID_POINTER);lift_audio_diag_snapshot(&after);assert(after.port[0].count[AD_ERRORS]==before.port[0].count[AD_ERRORS] && after.port[AUDIO_DIAG_OTHER].count[AD_ERRORS]==before.port[AUDIO_DIAG_OTHER].count[AD_ERRORS]+1);
 puts("AUDIO_DIAG_HLE_SILENCE_DROP_BACKEND_3D_PASS");
 assert(call("sceAudioOutClose",mem,h,0,0,0,0,0)==0);puts("AUDIO_HLE_PASS");return 0;}
