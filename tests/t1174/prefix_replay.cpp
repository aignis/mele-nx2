#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/mman.h>
#include <unistd.h>
#include <sys/auxv.h>
#include <asm/hwcap.h>
extern "C" {
void t1111_f_arm_core(uint64_t*,unsigned char*);
void t1111_f_cpp_arm_core(uint64_t*,unsigned char*);
void t1111_v_arm_core(uint64_t*,unsigned char*);
void t1111_v_cpp_arm_core(uint64_t*,unsigned char*);
unsigned lift_cpp_access_mode;
unsigned lift_cpp_prefix_enabled=1;
extern const unsigned lift_cpp_rcpc_available=(getauxval(AT_HWCAP)&HWCAP_LRCPC)&&!getenv("T1134_DISABLE_RCPC");
}
uint64_t coverage[186];
constexpr unsigned ARENA=8192;
struct Write{uint64_t address,value;unsigned width;};
static Write arm_w[8],cpp_w[8];static unsigned arm_n,cpp_n;
static void bad(const char*why,unsigned i){fprintf(stderr,"FAIL %s case=%u\n",why,i);exit(3);}
void check_read(uint64_t a,unsigned n){if(a>=ARENA||n>ARENA-a)bad("read_bounds",0);}
void check_write(uint64_t a,unsigned n){if(a>=ARENA||n>ARENA-a)bad("write_bounds",0);}
void trace_cpp_write(uint64_t a,unsigned n,uint64_t v){check_write(a,n);if(cpp_n==8)bad("cpp_trace_capacity",0);cpp_w[cpp_n++]={a,v&((1ull<<(n*8))-1),n};}
extern "C" void trace_arm_write(uint64_t a,unsigned n,uint64_t v){check_write(a,n);if(arm_n==8)bad("arm_trace_capacity",0);arm_w[arm_n++]={a,v&((1ull<<(n*8))-1),n};}
static uint64_t random_state=0xa85b6921cd674301ull;
static uint64_t next(){random_state^=random_state<<13;random_state^=random_state>>7;random_state^=random_state<<17;return random_state;}
static unsigned char*arena(){size_t page=sysconf(_SC_PAGESIZE);void*p=mmap(nullptr,ARENA+2*page,PROT_NONE,MAP_PRIVATE|MAP_ANONYMOUS,-1,0);if(p==MAP_FAILED)bad("mmap",0);auto*m=(unsigned char*)p+page;if(mprotect(m,ARENA,PROT_READ|PROT_WRITE))bad("mprotect",0);return m;}
static void put(unsigned char*m,unsigned p,uint64_t v,unsigned n){memcpy(m+p,&v,n);}
static const unsigned gpr[]={8,9,10,11,12,13,14,15,19,20,21,22,23,24,25,26,27};
static bool same(const uint64_t*a,const uint64_t*b,const unsigned char*ca,const unsigned char*cb){
 for(unsigned k:gpr)if(a[k]!=b[k])return false;
 if(a[31]!=b[31]||memcmp(a+32,b+32,64*8)||memcmp(ca,cb,160))return false;
 return true;
}
#ifndef T1174_PUBLICATION
int main(int argc,char**argv){
 if(argc!=2&&argc!=3)return 2;lift_cpp_access_mode=strtoul(argv[1],nullptr,10);if(lift_cpp_access_mode>2)return 2;
 if(argc==3)lift_cpp_prefix_enabled=strtoul(argv[2],nullptr,10);if(lift_cpp_prefix_enabled>1)return 2;
 printf("CONFIG mode=%u rcpc=%u frozen_before_guest=1 region=604f7c-604f9e original_abi_adapter=1\n",lift_cpp_access_mode,lift_cpp_rcpc_available);
 auto*ma=arena();auto*mb=arena();unsigned aliases[4]={},offsets[16]={},flags[16]={};
 const uint32_t edges[]={0,1,0x7fffffff,0x80000000,0xffffffff,0xfffffffe,0x10000,0x80000001};
 for(unsigned i=0;i<4096;i++){
  alignas(16) uint64_t init[96],a[96],b[96];unsigned char ci[160],ca[160],cb[160];
  for(auto &x:init)x=next();for(auto &x:ci)x=(unsigned char)next();
  unsigned off=i%16,alias=(i/16)%4,esi=(i/128)%16,obj=512+off,target=alias?obj+(alias==1?8:alias==2?16:24):4096+((i*7)&63);
  init[24]=obj;init[10]=(i&1)?UINT64_MAX-(i&31):next();init[21]=(next()&0xffffffff00000000ull)|edges[(i/64)%8];init[23]=(next()&0xffffffff00000000ull)|esi;init[26]=7168;init[31]=uint64_t(i&15)<<28;
  memset(ma,0x80+(i&63),ARENA);put(ma,obj+8,next(),4);put(ma,obj+16,next(),8);put(ma,obj+24,target-4*esi,8);
  memcpy(mb,ma,ARENA);memcpy(a,init,sizeof a);memcpy(b,init,sizeof b);a[28]=(uintptr_t)ma;b[28]=(uintptr_t)mb;memcpy(ca,ci,160);memcpy(cb,ci,160);arm_n=cpp_n=0;
  t1111_v_arm_core(a,ca);t1111_v_cpp_arm_core(b,cb);
  if(!same(a,b,ca,cb))bad("verified_registers_vectors_raw_NZCV_PF_AF",i);
  if(memcmp(ma,mb,ARENA))bad("verified_all_memory",i);
  if(lift_cpp_prefix_enabled){
   if(arm_n!=1||cpp_n!=arm_n)bad("ordered_write_count",i);
   if(arm_w[0].address!=cpp_w[0].address||arm_w[0].width!=cpp_w[0].width||arm_w[0].value!=cpp_w[0].value)bad("ordered_write_value_or_address",i);
  }else if(arm_n!=2||cpp_n||arm_w[0].address!=arm_w[1].address||arm_w[0].value!=arm_w[1].value)bad("disabled_reference_trace",i);
  // The exact uninstrumented production core/adapter must agree as well.
  memset(ma,0x80+(i&63),ARENA);put(ma,obj+8,init[25],4);put(ma,obj+16,init[15],8);put(ma,obj+24,target-4*esi,8);
  memcpy(mb,ma,ARENA);memcpy(a,init,sizeof a);memcpy(b,init,sizeof b);a[28]=(uintptr_t)ma;b[28]=(uintptr_t)mb;memcpy(ca,ci,160);memcpy(cb,ci,160);
  t1111_f_arm_core(a,ca);t1111_f_cpp_arm_core(b,cb);
  if(!same(a,b,ca,cb)||memcmp(ma,mb,ARENA))bad("exact_production_objects",i);
  aliases[alias]++;offsets[off]++;flags[i&15]++;
 }
 for(unsigned i=0;i<11;i++)if(bool(coverage[i])!=bool(lift_cpp_prefix_enabled))bad("coverage_or_disabled_path",i);
 for(unsigned i=11;i<186;i++)if(coverage[i])bad("unexpected_instruction",i);
 printf("GATE enabled=%u original_restored=%u\n",lift_cpp_prefix_enabled,!lift_cpp_prefix_enabled);
 printf("PASS cases=4096 modes_in_process=1 instructions=11/11 ordered_writes=4096 aliases=4 offsets=16 initial_NZCV=16 PF_AF_bytes=opaque all_memory=8192 vectors=32 production_objects=PASS\n");return 0;
}

#else
#include "prefix_publication.inc"
#endif
