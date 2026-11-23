#include "lift_hle_io.h"
#include <assert.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
static unsigned opened,submitted,drained,last_channels,last_frames; static int32_t last_volume[8];
int lift_audio_open(void){opened++;return 1;}
void lift_audio_submit(const int16_t *p,unsigned n,unsigned c,const int32_t v[8]){assert(p);submitted++;last_frames=n;last_channels=c;memcpy(last_volume,v,sizeof last_volume);}
void lift_audio_drain(void){drained++;}
static uint64_t call(const char *name,uint8_t *mem,uint64_t a0,uint64_t a1,uint64_t a2,uint64_t a3,uint64_t a4,uint64_t a5){uint64_t a[38]={0},ret=0;a[5]=a0;a[4]=a1;a[3]=a2;a[2]=a3;a[10]=a4;a[11]=a5;assert(me1_io_hle(name,a,mem,65536,&ret));return ret;}
int main(void){uint8_t mem[65536]={0};me1_io_reset();assert(call("sceAudioOutInit",mem,0,0,0,0,0,0)==0);
 uint64_t h=call("sceAudioOutOpen",mem,0,0,0,256,48000,2);assert(opened==1);
 int32_t vol=16384;memcpy(mem+0x100,&vol,4);assert(call("sceAudioOutSetVolume",mem,h,3,0x100,0,0,0)==0);
 assert(call("sceAudioOutOutput",mem,h,0x1000,0,0,0,0)==256);assert(submitted==1 && last_channels==8 && last_frames==256 && last_volume[0]==16384 && last_volume[1]==16384 && last_volume[2]==32768);
 assert(call("sceAudioOutOutput",mem,h,65535,0,0,0,0)==ME1_AUDIO_ERROR_INVALID_POINTER);
 assert(call("sceAudioOutOutput",mem,h,0,0,0,0,0)==0 && drained==1);
 uint64_t ptr=0x2000;memcpy(mem+0x300,&h,8);memcpy(mem+0x308,&ptr,8);assert(call("sceAudioOutOutputs",mem,0x300,1,0,0,0,0)==256 && submitted==2);
 uint64_t h2=call("sceAudioOutOpen",mem,0,0,0,256,48000,1);assert(opened==2);assert(call("sceAudioOutOutput",mem,h2,0x4000,0,0,0,0)==256 && submitted==3 && last_channels==2);
 assert(call("sceAudioOutClose",mem,h,0,0,0,0,0)==0);puts("AUDIO_HLE_PASS");return 0;}
