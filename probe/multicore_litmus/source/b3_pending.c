#include <stdint.h>
#include <string.h>
#include "platform.h"
#include "label_access.h"
#define GNM_GUEST_SIZE 4096u
static _Alignas(128) uint8_t guest[4096];
static uint64_t st_labels,st_bad,st_draws,st_dispatches,st_label_split;
#ifndef __SWITCH__
#define GNM_HOST_TEST_CLOCK p_ticks
#endif
static void me1_log(const char*s,uint64_t v){(void)s;(void)v;}
#include "b3-producer.inc"
void t38_b3_reset(void){memset(guest,0,sizeof guest);st_bad=st_labels=0;}
void t38_b3_write(unsigned mode,uint32_t seq){
 if(mode==3)put_label(512,1,seq,0);
 else if(mode==4){
  uint32_t *b=(uint32_t*)(void*)(guest+128);
  b[0]=(3u<<30)|(5u<<16)|(IT_WRITE_DATA<<8);b[1]=5u<<8;b[2]=512;b[3]=0;
  b[4]=seq;b[5]=seq;b[6]=0xabcdef00;
  process_locked(128,7,0);
 }else{put_label(512,2,seq,~seq);put_label(1024,3,0,0);put_label(1536,4,0,0);}
}
uint32_t t38_b3_flag(unsigned mode){return label_load32_acquire(guest+512+(mode==4?4:0));}
uint32_t t38_b3_first(void){return label_load32_acquire(guest+512);}
uint64_t t38_b3_whole(unsigned index){return __atomic_load_n((uint64_t*)(void*)(guest+512+index*512),__ATOMIC_ACQUIRE);}
uint64_t t38_b3_bad(void){return st_bad;}
