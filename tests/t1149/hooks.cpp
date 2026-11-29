#include "hooks.h"
#include <cassert>
#include <cstring>
#include <cstdio>
#include <cstdlib>
#include <cstdint>
using namespace SlmHooks;
static unsigned calls;
static unsigned char mem[208],arena[96],vkdev[32000],md[64],ops[88],push_mem[208],push_arena[96];
static uint32_t data[1024];
static int Alloc(void*,void*,uint64_t,uint64_t,uint32_t,void** out){++calls;*out=mem;return 0;}
static int Fail(void*,void*,uint64_t,uint64_t,uint32_t,void**){++calls;return -2;}
static void Put(void* p,size_t o,uint64_t v){memcpy((char*)p+o,&v,8);}
static uint64_t Addr(void* p){return (uintptr_t)p;}
static uint32_t Header(uint32_t method,uint32_t count=1,uint32_t op=1){return (op<<29)|(count<<16)|(1<<13)|(method/4);}
int main(int argc,char** argv){
 assert(argc==2);const char* mode=argv[1];
 Put(vkdev,6544,Addr(md));Put(md,0,Addr(ops));Put(md,16,0x10000);Put(md,24,0x10000000);
 for(unsigned i=0;i<11;++i)Put(ops,i*8,Addr((void*)&Alloc));
 Put(md,32,Addr(mem+16));Put(md,40,Addr(mem+16));
 Put(mem,8,Addr(md));Put(mem,16,Addr(md+32));Put(mem,24,Addr(md+32));
 Put(mem,48,4096);Put(mem,56,Addr(mem+104));Put(mem,128,0x20000);Put(mem,144,Addr(arena));
 Put(mem,160,Addr(data));Put(mem,168,0x20000);Put(mem,184,sizeof(data));arena[57]=1;
 Put(vkdev,31296+24,Addr(mem));Put(vkdev,31296+32,0x80000000200ull);
 if(!strcmp(mode,"failure"))Put(ops,32,Addr((void*)&Fail));
 if(!strcmp(mode,"unmapped"))arena[57]=0;
 assert(Install(vkdev));Start();
 if(!strcmp(mode,"budget")){auto before=Read();assert(!Admit(Limit));assert(Read().live==before.live);assert(!BeforeSubmit(0xc018481b,nullptr,data,8));assert(!calls);}
 else if(!strcmp(mode,"account")){assert(Admit(8192));Allocated(data,8192);assert(Read().live==4*1024*1024+8192);Freed(data);assert(Read().live==4*1024*1024);Freed(vkdev);assert(Read().live==4*1024*1024);assert(Good());}
 else if(!strcmp(mode,"gpuaccount")||!strcmp(mode,"gpubudget")){
 void* vtable=nullptr;memcpy(&vtable,md,8);void* f=nullptr;memcpy(&f,(char*)vtable+32,8);void* out=nullptr;
 if(!strcmp(mode,"gpubudget")){assert(((decltype(&Alloc))f)(md,nullptr,Limit+1,0,0,&out)==-2);assert(!calls&&!Good());}
 else{assert(((decltype(&Alloc))f)(md,nullptr,4096,0,0,&out)==0);assert(calls==1);assert(Read().live==4*1024*1024+8192);Freed(mem);assert(Read().live==4*1024*1024&&Good());}
 }
 else if(!strcmp(mode,"failure")){void* vtable=nullptr;memcpy(&vtable,md,8);void* f=nullptr;memcpy(&f,(char*)vtable+32,8);void* out=nullptr;assert(((decltype(&Fail))f)(md,nullptr,4096,0,0,&out)==-2);assert(calls==1&&!Good());assert(!BeforeSubmit(0xc018481b,nullptr,data,8));}
 else{
   auto b=Snapshot();assert(b.va==0x20000&&b.size==4096&&b.per_warp==512&&b.per_tpc==0x800);
   // One mapped allocation contains push, QMD and native code. No GPU is consulted.
   uint32_t* qmd=data+128;qmd[18]=0x30;qmd[23]=256;qmd[48]=0x20800;
   data[512]=0x01020304;
   Expect(b,true,256,16);
   unsigned n=0;auto emit=[&](uint32_t method,uint32_t value){data[n++]=Header(method);data[n++]=value;};
   emit(0,0xc6c0);emit(0x790,0);emit(0x794,0x20000);emit(0x2e4,0);emit(0x2e8,0x800);emit(0x2b4,0x20200>>8);
   uint32_t entries[]={0x20000,(n<<10)|0x200};uint32_t control[6]={0,0,1,0,0,0};
   if(!strcmp(mode,"freed_mapping"))Freed(mem);
   bool bad=!strcmp(mode,"badqmd")||!strcmp(mode,"badaddress")||!strcmp(mode,"unmapped")||!strcmp(mode,"packet")||!strcmp(mode,"freed_mapping");
   if(!strcmp(mode,"badqmd"))qmd[23]=128;
   if(!strcmp(mode,"badaddress"))data[5]=0x40000;

   if(!strcmp(mode,"packet"))data[0]=0xe0000000;
   assert(BeforeSubmit(0xc018481b,control,entries,sizeof(entries))==!bad);
   assert(Matched()==!bad);
   if(!bad){const void* code=nullptr;assert(NativeCode(&code)==16);assert(*(uint32_t*)code==0x01020304);AfterSubmit(1);assert(!Good());}
 }
 Stop();void* restored=nullptr;memcpy(&restored,md,8);assert(restored==ops||!Good());
 if(!Good())assert(!BeforeSubmit(0xc018481b,nullptr,nullptr,0));
 printf("PASS %s\n",mode);
}
