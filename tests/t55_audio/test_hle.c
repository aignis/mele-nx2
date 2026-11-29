/* SPDX-License-Identifier: GPL-2.0-or-later */
#include "lift_hle_io.h"
#include "lift_audio_diag.h"
#include <assert.h>
#include <stdio.h>
#include <string.h>
static unsigned opens,submits,drains,fail;
static int16_t output[4096];static int32_t volume[8];
int lift_audio_open(void){opens++;return !fail;}
void lift_audio_drain(void){drains++;}
void lift_audio_submit_port(unsigned p,const void *s,unsigned n,unsigned fmt,const int32_t *v){(void)p;assert(fmt==1);assert(n<=2048);memcpy(output,s,n*4);memcpy(volume,v,32);submits++;}
void lift_audio_submit(const void *s,unsigned n,unsigned f,const int32_t *v){lift_audio_submit_port(0,s,n,f,v);}
static _Alignas(8) unsigned char mem[65536];
static uint64_t call(const char *n,uint64_t x,uint64_t y,uint64_t z,uint64_t w,uint64_t v){
 uint64_t a[38]={0},r=~0ull;a[5]=x;a[4]=y;a[3]=z;a[2]=w;a[10]=v;assert(me1_io_hle(n,a,mem,sizeof mem,&r));return r;
}
#define C(n,x,y,z,w,v) call("sceAudio3d" n,x,y,z,w,v)
static uint32_t get(unsigned p){uint32_t v;memcpy(&v,mem+p,4);return v;}
static void put(unsigned p,uint64_t v,unsigned n){memcpy(mem+p,&v,n);}
int main(void){
 assert(C("PortPush",0,0,0,0,0)==0x80ea0007);
 assert(C("Initialize",1,0,0,0,0)==0x80ea0004);
 assert(C("Initialize",0,0,0,0,0)==0 && !opens);
 assert(C("Initialize",0,0,0,0,0)==0x80ea0007);
 assert(C("GetDefaultOpenParameters",65530,0,0,0,0)==0x80ea0004);
 assert(!C("GetDefaultOpenParameters",256,0,0,0,0));
 assert(!C("PortOpen",255,256,512,0,0));uint32_t p=get(512);assert(!opens);
 assert(C("PortOpen",255,65530,512,0,0)==0x80ea0004);
 assert(!C("ObjectReserve",p,520,0,0,0));uint32_t o=get(520);
 /* PCM ABI: format@0, guest pointer@8, count@16; attrs id@0, ptr@8, size@16. */
 put(1024,0,24);put(1032,4096,8);put(1040,256,4);
 for(unsigned i=0;i<256;i++){int16_t s=8192;memcpy(mem+4096+2*i,&s,2);}
 put(2048,1,4);put(2056,1024,8);put(2064,24,8);
 put(2072,5,4);put(2080,3000,8);put(2088,4,8);float gain=0.5f;memcpy(mem+3000,&gain,4);
 assert(!C("ObjectSetAttributes",p,o,2,2048,0));
 memset(mem+4096,0,512); /* queue owns its copy */
 assert(!C("PortAdvance",p,0,0,0,0));
 assert(!C("PortGetQueueLevel",p,530,534,0,0) && get(530)==1 && get(534)==1);
 assert(!C("PortAdvance",p,0,0,0,0));
 assert(C("PortAdvance",p,0,0,0,0)==0x80ea0007);
 assert(!C("PortPush",p,0,0,0,0));assert(submits==1 && output[0]==4095 && output[1]==4095);
 assert(volume[0]==32768 && volume[1]==32768);
 uint64_t h=0x207f0000u,a[38]={0},r;a[5]=h;a[4]=3;a[3]=3010;put(3010,16384,4);
 assert(me1_io_hle("sceAudioOutSetVolume",a,mem,sizeof mem,&r) && !r);
 assert(!C("PortFlush",p,0,0,0,0) && submits==2 && volume[0]==16384);
 /* Backend failure is returned and closing/reopening does not leak logical handles. */
 assert(!C("PortAdvance",p,0,0,0,0));fail=1;assert(C("PortFlush",p,0,0,0,0)==0x80260001u);fail=0;
 assert(!C("PortClose",p,0,0,0,0));assert(C("PortClose",p,0,0,0,0)==0x80ea0002);
 for(unsigned i=0;i<24;i++){
  assert(!C("PortOpen",255,256,512,0,0));p=get(512);
  assert(!C("PortAdvance",p,0,0,0,0));assert(!C("PortFlush",p,0,0,0,0));
  assert(!C("PortClose",p,0,0,0,0));
 }
 assert(!C("PortOpen",255,256,512,0,0));p=get(512);
 assert(!C("ObjectReserve",p,520,0,0,0));o=get(520);
 put(1032,65535,8);assert(C("ObjectSetAttributes",p,o,1,2048,0)==0x80ea0004);
 assert(!C("ObjectUnreserve",p,o,0,0,0));assert(C("ObjectUnreserve",p,o,0,0,0)==0x80ea0003);
 assert(C("ObjectSetAttributes",p,o,1,2048,0)==0x80ea0003);
 /* Float bed, stereo polarity, clipping, and per-port state after reopen. */
 for(unsigned i=0;i<256;i++){float l=2.0f,r=-0.5f;memcpy(mem+4096+8*i,&l,4);memcpy(mem+4100+8*i,&r,4);}
 assert(!C("BedWrite",p,2,1,4096,256));assert(!C("PortAdvance",p,0,0,0,0));
 assert(!C("PortFlush",p,0,0,0,0));assert(output[0]==32767 && output[1]==-16383);
 assert(C("BedWrite",p,2,2,4096,256)==0x80ea0004);
 assert(!C("Terminate",0,0,0,0,0));assert(C("PortPush",p,0,0,0,0)==0x80ea0007);
 assert(!C("Initialize",0,0,0,0,0));assert(!C("Terminate",0,0,0,0,0));
 puts("AUDIO3D_INIT_PCM_GAIN_QUEUE_PUSH_ERROR_CLOSE_REOPEN_PASS");
}

unsigned lift_audio_submit_checked_port(unsigned p,const void *s,unsigned n,unsigned f,const int32_t *v){lift_audio_submit_port(p,s,n,f,v);return n;}
