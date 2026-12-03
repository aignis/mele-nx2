#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <stdlib.h>
extern "C" void t1111_f_arm_core(uint64_t*,unsigned char*);
extern "C" void t1111_f_cpp_arm_core(uint64_t*,unsigned char*);
extern "C" { unsigned t2548_enabled; }
uint64_t coverage[317];
static uint64_t rng=0x123456789abcdefULL;
static uint64_t random64(){rng^=rng<<13;rng^=rng>>7;rng^=rng<<17;return rng;}
static unsigned char ma[4096],mb[4096];
static unsigned char ca[160],cb[160];
static uint64_t a[96],b[96];
#include "targets.h"
int main(int argc,char**argv){
 t2548_enabled=argc>1?atoi(argv[1]):0;
 unsigned outputs[65]={};unsigned cases=0;uint64_t digest=0;
 for(unsigned target=0;target<64;target++)for(unsigned near=0;near<3;near++)for(unsigned flags=0;flags<16;flags++)for(unsigned aux=0;aux<4;aux++)for(unsigned rcx=0;rcx<2;rcx++){
  for(auto &v:a)v=random64();for(auto &v:ma)v=uint8_t(random64());for(auto &v:ca)v=uint8_t(random64());
  a[24]=(target<63?targets[target]:random64())+near-1;
  a[21]=rcx?a[24]:random64();a[26]=1024+(cases%16);a[28]=(uintptr_t)ma;a[31]=uint64_t(flags)<<28;
  ca[0x9c]=aux&1;ca[0x9d]=aux>>1;
  memcpy(b,a,sizeof a);b[28]=(uintptr_t)mb;memcpy(mb,ma,sizeof ma);memcpy(cb,ca,sizeof ca);
  t1111_f_arm_core(a,ca);t1111_f_cpp_arm_core(b,cb);
  const unsigned slots[]={8,9,10,11,12,13,14,15,16,19,20,21,22,23,24,25,26,27,29,31};
  for(unsigned k:slots)if(a[k]!=b[k]){fprintf(stderr,"FAIL case=%u target=%u near=%u flags=%u aux=%u rcx=%u slot=%u a=%llx b=%llx\n",cases,target,near,flags,aux,rcx,k,(unsigned long long)a[k],(unsigned long long)b[k]);return 1;}
  if(memcmp(a+32,b+32,64*8)||memcmp(ca,cb,sizeof ca)||memcmp(ma,mb,sizeof ma)){fprintf(stderr,"FAIL SIMD/context/memory case=%u\n",cases);return 1;}
  if(a[19]<=63)outputs[a[19]]++;else if(a[19]==UINT32_MAX)outputs[64]++;else return 2;
  digest=(digest*0x100000001b3ULL)^a[19]^a[31]^ca[0x9c]^ca[0x9d];cases++;
 }
 unsigned covered=0;for(auto v:coverage)covered+=v!=0;
#ifndef T2548_NO_COVERAGE
 if(t2548_enabled&&covered!=317){fprintf(stderr,"FAIL coverage=%u/317\n",covered);return 1;}
#endif
 for(unsigned k=0;k<65;k++)if((outputs[k]!=0)!=expected_outputs[k]){fprintf(stderr,"FAIL output coverage value=%u count=%u\n",k,outputs[k]);return 1;}
 printf("PASS mode=%u cases=%u instructions=%u/317 GPR_RIP_RSP_SIMD_NZCV_PF_AF_context_stack=equal digest=%016llx\n",t2548_enabled,cases,covered,(unsigned long long)digest);return 0;
}
