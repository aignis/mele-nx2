#include "machine.h"
#include <assert.h>
#include <stdio.h>
#include <stdlib.h>
void overlap_step(GuestContext*);
[[noreturn]] void fail(uint64_t a){fprintf(stderr,"unexpected memory/PC failure %llx\n",(unsigned long long)a);abort();}
static unsigned writes;static uint64_t write_address,write_value;static size_t write_size;
extern "C" void t2893_write(uint64_t a,const void*v,size_t n){writes++;write_address=a;write_size=n;write_value=0;assert(n<=8);memcpy(&write_value,v,n);}
static uint8_t mem[0x30000],expected_mem[sizeof mem];
static uint64_t get(uint64_t p){uint64_t v;memcpy(&v,mem+p,8);return v;}
static void put(uint64_t p,uint64_t v){memcpy(mem+p,&v,8);memcpy(expected_mem+p,&v,8);}
static void same(const GuestContext&c,const GuestContext&e){assert(!memcmp(&c,&e,sizeof c));assert(!memcmp(mem,expected_mem,sizeof mem));}
static void trace(uint64_t entry,unsigned phase,const GuestContext&c,uint64_t initial){
 uint64_t hash=1469598103934665603ULL;for(auto b:mem){hash^=b;hash*=1099511628211ULL;}
 printf("{\"entry\":\"%llx\",\"phase\":%u,\"rip\":\"%llx\",\"rsp\":\"%llx\",\"initial_rsp\":\"%llx\",\"mem_initial_minus8\":\"%llx\",\"mem_initial\":\"%llx\",\"memory_fnv64\":\"%llx\",\"xmm0\":[\"%llx\",\"%llx\"],\"xmm5\":[\"%llx\",\"%llx\"],\"writes\":%u}\n",
 (unsigned long long)entry,phase,(unsigned long long)c.rip,(unsigned long long)c.rsp,(unsigned long long)initial,(unsigned long long)get(initial-8),(unsigned long long)get(initial),(unsigned long long)hash,(unsigned long long)c.xmm[0].u64[0],(unsigned long long)c.xmm[0].u64[1],(unsigned long long)c.xmm[5].u64[0],(unsigned long long)c.xmm[5].u64[1],writes);
}
int main(int argc,char**argv){
 assert(argc==3);uint64_t oracle[4];FILE*f=fopen(argv[1],"rb");assert(f&&fread(oracle,sizeof oracle,1,f)==1);fclose(f);
 assert(oracle[0]==0xf8cd&&oracle[1]==8&&oracle[2]==0x10007&&oracle[3]==0);
 uint64_t entry=strtoull(argv[2],nullptr,16);assert(entry==0x133f80d||entry==0x133f80f||entry==0x133f810);unsigned cases=0;
 const uint64_t stack_starts[]={0x400,0x401,0x10000};
 for(uint64_t initial: stack_starts)for(unsigned flags=0;flags<64;flags++){
  memset(mem,0xa5,sizeof mem);memcpy(expected_mem,mem,sizeof mem);writes=0;
  GuestContext c{};c.mem_base=mem;c.mem_size=sizeof mem;c.rip=entry;c.rsp=initial;c.rax=0x300000;
  c.cf=flags&1;c.pf=(flags>>1)&1;c.af=(flags>>2)&1;c.zf=(flags>>3)&1;c.sf=(flags>>4)&1;c.of=(flags>>5)&1;c.df=1;
  for(unsigned n=0;n<16;n++){c.xmm[n].u64[0]=0x123456789abcdef0ULL+n;c.xmm[n].u64[1]=0xfedcba9876543210ULL+n;c.ymmh[n].u64[0]=~uint64_t(n);c.ymmh[n].u64[1]=n+5;}
  c.xmm[2].u64[0]=0x0f0f0f0f0f0f0f0fULL;c.xmm[2].u64[1]=0xf0f0f0f0f0f0f0f0ULL;
  put(initial,0x300000);put(initial+oracle[0],0xdec0de);GuestContext e=c;
  bool log=initial==0x400&&flags==0;unsigned phase=0;if(log)trace(entry,phase++,c,initial);
  if(entry==0x133f80d){
   for(unsigned k=0;k<2;k++)e.xmm[0].u64[k]=c.xmm[0].u64[k]&c.xmm[2].u64[k];e.ymmh[0]={};e.rip=0x133f811;
   overlap_step(&c);same(c,e);assert(writes==0);if(log)trace(entry,phase++,c,initial);
   e.xmm[5]=e.xmm[0];e.ymmh[5]={};e.rip=0x133f815;overlap_step(&c);same(c,e);if(log)trace(entry,phase++,c,initial);
   e.rip=c.rax;overlap_step(&c);same(c,e);assert(writes==0);if(log)trace(entry,phase++,c,initial);
  }else{
   if(entry==0x133f80f){
    e.rsp=initial-8;e.rip=0x133f810;memcpy(expected_mem+initial-8,&initial,8);
    overlap_step(&c);same(c,e);assert(writes==1&&write_address==initial-8&&write_size==8&&write_value==initial+oracle[3]);if(log)trace(entry,phase++,c,initial);
   }
   uint64_t target=get(c.rsp);e.rsp+=oracle[0];e.rip=target;unsigned before=writes;
   overlap_step(&c);same(c,e);assert(writes==before);assert(c.rip==(entry==0x133f80f?initial:0x300000));if(log)trace(entry,phase++,c,initial);
  }
  cases++;
 }
 // Immediate boundaries and plain near RET, all read the old stack before adjustment.
 unsigned boundary=0;
 if(entry==0x133f810)for(unsigned n=0;n<3;n++){
  memset(mem,0x5a,sizeof mem);memcpy(expected_mem,mem,sizeof mem);writes=0;
  GuestContext c{};c.mem_base=mem;c.mem_size=sizeof mem;c.rip=0x1000+n*16;c.rsp=0x2000;put(c.rsp,0x300000);
  GuestContext e=c;e.rip=0x300000;e.rsp+=n==1?oracle[2]:oracle[1];overlap_step(&c);same(c,e);assert(writes==0);boundary++;
 }
 printf("{\"result\":\"PASS\",\"entry\":\"%llx\",\"cases\":%u,\"boundary_ret\":%u}\n",(unsigned long long)entry,cases,boundary);
}
