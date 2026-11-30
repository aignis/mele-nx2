#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "probe_parameters.h"
extern "C" void t1111_f_arm_core(uint64_t*,unsigned char*);
extern "C" void t1111_f_cpp_arm_core(uint64_t*,unsigned char*);
static uint64_t seed=0x1788acbe45107403ull;
static uint64_t next(){seed^=seed<<13;seed^=seed>>7;seed^=seed<<17;return seed;}
static const unsigned guest_regs[]={8,9,10,11,12,13,14,15,19,20,21,22,23,24,25,26,27};
int main(){
 const uint64_t edge[]={0,1,2,3,0x7fffffff,0x80000000,0xffffffff,0x100000000,0x7fffffffffffffffull,0x8000000000000000ull,UINT64_MAX,0x5555555555555555ull,0xaaaaaaaaaaaaaaaaull};
 for(unsigned i=0;i<4096;i++){
  alignas(16)uint64_t a[96],b[96];unsigned char ca[160],cb[160];for(auto&x:a)x=next();for(auto&x:ca)x=next();
  uint64_t mask=WIDTH0==64?UINT64_MAX:(UINT64_MAX>>(64-WIDTH0));a[REG0]=(a[REG0]&~mask)|(edge[(i>>4)%13]&mask);
  if(REG1!=99&&REG1!=REG0)a[REG1]=edge[(i>>1)%13];
  if(SHIFTREG!=99)a[SHIFTREG]=(a[SHIFTREG]&~255ull)|(i&255);
  a[31]=uint64_t((i>>8)&15)<<28;memcpy(b,a,sizeof a);memcpy(cb,ca,160);
  t1111_f_arm_core(a,ca);t1111_f_cpp_arm_core(b,cb);
  bool ok=a[31]==b[31]&&!memcmp(ca,cb,160)&&!memcmp(a+32,b+32,64*8);
  for(unsigned r:guest_regs)ok=ok&&a[r]==b[r];
  if(!ok){fprintf(stderr,"FAIL pc=%x case=%u flags_arm=%llx flags_cpp=%llx PF=%u/%u AF=%u/%u\n",PROBE_PC,i,(unsigned long long)a[31],(unsigned long long)b[31],ca[156],cb[156],ca[157],cb[157]);return 3;}
 }
 printf("PASS pc=%x cases=4096 initial_NZCV=16 shift_counts=256 PF_AF=opaque subregister_upper=checked vectors=32\n",PROBE_PC);return 0;
}
