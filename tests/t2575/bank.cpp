#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
extern "C" void run_original(uint64_t*),run_candidate(uint64_t*),callback_guest(),reentrant_guest(),reentrant_guest_original(),_fn_0xe90700();
uint64_t coverage[128];
static thread_local bool reference_execution;
extern "C" void me1_diag_block(){}
extern "C" void* recomp_lookup_guest(uint64_t pc){
 if(pc==0xe90700)return (void*)_fn_0xe90700;
 if(pc==0x300000)return (void*)callback_guest;
 if(pc==0x300010)return reference_execution?(void*)reentrant_guest_original:(void*)reentrant_guest;
 return nullptr;
}
static uint64_t rng=0x9e3779b97f4a7c15ULL;
static uint64_t random64(){rng^=rng<<13;rng^=rng>>7;rng^=rng<<17;return rng;}
constexpr size_t M=0x2800000;
static void put(unsigned char*m,size_t off,uint64_t v){memcpy(m+off,&v,8);}
static uint64_t get(unsigned char*m,size_t off){uint64_t v;memcpy(&v,m+off,8);return v;}
int main(){
 auto ma=(unsigned char*)calloc(1,M),mb=(unsigned char*)calloc(1,M);if(!ma||!mb)return 2;
 alignas(16) unsigned char ca[832],cb[832];alignas(16) uint64_t a[100],b[100];unsigned cases=0;
 for(unsigned kind=0;kind<5;kind++)for(unsigned flags=0;flags<16;flags++)for(unsigned aux=0;aux<4;aux++){
  // Entire guest memory starts deterministic; only the declared sparse region
  // and globals may change. The comparison below covers all allocated bytes.
  memset(ma,0,0x24000);
  for(auto &v:a)v=random64();for(auto &v:ca)v=uint8_t(random64());
  a[24]=0x10000;a[26]=0x20000;a[27]=0x23000;a[28]=(uintptr_t)ma;a[31]=uint64_t(flags)<<28;
  a[96]=(aux&1)?0x400000:0;a[97]=(aux&2)?0x11:0;ca[0x9c]=aux&1;ca[0x9d]=aux>>1;
  put(ma,0x10000,0x13000);put(ma,0x10010,kind<2?1:0);put(ma,0x10018,0x11000);
  put(ma,0x11000,7);put(ma,0x11008,kind==1?0:1);put(ma,0x11010,0xaabbccddeeff1234ULL);
  put(ma,0x12010,1);put(ma,0x12018,0x14000);put(ma,0x14000,7);put(ma,0x14008,1);put(ma,0x14010,0xfeedface);
  put(ma,0x13010,kind==2?0x300000:kind==3?0x300010:0x300020);
  put(ma,0x20000,0x1234cafe);put(ma,0x23070,(uintptr_t)ca);
  memcpy(b,a,sizeof a);b[28]=(uintptr_t)mb;memcpy(cb,ca,sizeof ca);memcpy(mb,ma,M);put(mb,0x23070,(uintptr_t)cb);
  reference_execution=true;run_original(a);reference_execution=false;run_candidate(b);
  unsigned slots[]={8,9,10,11,12,13,14,15,16,19,20,21,22,23,24,25,26,27,29,31,96,97};
  for(unsigned k:slots)if(a[k]!=b[k]){printf("FAIL kind=%u flags=%u aux=%u slot=%u a=%llx b=%llx\n",kind,flags,aux,k,(unsigned long long)a[k],(unsigned long long)b[k]);return 1;}
  if(memcmp(a+32,b+32,512)){puts("FAIL SIMD");return 1;}
  for(unsigned i=0;i<832;i++)if(ca[i]!=cb[i]){printf("FAIL CTX832 kind=%u off=%x a=%x b=%x\n",kind,i,ca[i],cb[i]);return 1;}
  put(mb,0x23070,(uintptr_t)ca);
  if(memcmp(ma,mb,M)){for(unsigned i=0;i<M;i++)if(ma[i]!=mb[i]){printf("FAIL memory kind=%u off=%x a=%x b=%x\n",kind,i,ma[i],mb[i]);break;}return 1;}
  if(kind==0&&(a[19]!=0x11000||a[26]!=0x20008||get(ma,0x11010)!=0)){puts("FAIL required fixture");return 1;}
  cases++;
 }
 unsigned hit=0;for(auto v:coverage)hit+=v!=0;
 printf("PASS cases=%u direct_C_C guarded_fallback indirect_existing_dispatch missing_lookup_fallback reentrant CTX832 GPR RIP RSP SIMD32 NZCV PF AF FPCR FPSR full_memory coverage=%u\n",cases,hit);
 free(ma);free(mb);return 0;
}
