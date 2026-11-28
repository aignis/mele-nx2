/* SPDX-License-Identifier: GPL-2.0-or-later
 * Optional isolated console segment: call lift_audio3d_console_probe() before guest boot.
 * Uses the real dispatcher/backend; never enabled implicitly in a game build.
 * 440 Hz square at -18 dB, 1.024 s, close/reopen, then 660 Hz for 0.512 s.
 * Result must be zero; correlate LIFT_AUDIO_STATS device_pcm_samples with this interval.
 */
#include "lift_hle_io.h"
#include "lift_audio_sw2.h"
#include <stdint.h>
#include <string.h>
static _Alignas(8) uint8_t mem[16384];
static uint32_t call(const char *n,uint64_t x,uint64_t y,uint64_t z,uint64_t w,uint64_t v) {
 uint64_t a[38]={0},r=0;a[5]=x;a[4]=y;a[3]=z;a[2]=w;a[10]=v;
 if(!me1_io_hle(n,a,mem,sizeof mem,&r))return 0xffffffff;
 return (uint32_t)r;
}
#define C(n,x,y,z,w,v) call("sceAudio3d" n,x,y,z,w,v)
int lift_audio3d_console_probe(void) {
 uint32_t rc=C("Initialize",0,0,0,0,0);if(rc)return (int)rc;
 for(unsigned pass=0;pass<2;pass++) {
  rc=C("GetDefaultOpenParameters",256,0,0,0,0);if(rc)break;
  rc=C("PortOpen",255,256,512,0,0);if(rc)break;
  uint32_t port;memcpy(&port,mem+512,4);
  unsigned phase=0;
  for(unsigned frame=0;frame<(pass?96u:192u);frame++) {
   for(unsigned i=0;i<256;i++) {
    int16_t v=phase<24000?4096:-4096;phase=(phase+(pass?660:440))%48000;
    memcpy(mem+4096+4*i,&v,2);memcpy(mem+4098+4*i,&v,2);
   }
   rc=C("BedWrite",port,2,0,4096,256);if(rc)break;
   rc=C("PortAdvance",port,0,0,0,0);if(rc)break;
   rc=C("PortPush",port,1,0,0,0);if(rc)break;
  }
  if(!rc)rc=C("PortFlush",port,0,0,0,0);
  lift_audio_drain();
  uint32_t close=C("PortClose",port,0,0,0,0);if(!rc)rc=close;
  if(rc)break;
 }
 uint32_t term=C("Terminate",0,0,0,0,0);return (int)(rc?rc:term);
}
