#include "hooks.h"
extern "C" {
#include "nvkmd_nvgpu_native_batch.h"
}
#include <cassert>
#include <cstdint>
#include <cstdio>
#include <cstring>
using namespace SlmHooks;
static unsigned sends,queries;
extern "C" const char* lift_session_build(){assert(false);return "unused";}
extern "C" const char* lift_session_run(){assert(false);return "unused";}
extern "C" int lift_session_fatal_write(const char*,unsigned long){assert(false);return 0;}
extern "C" uint32_t nvIoctl(uint32_t,uint32_t,void*){++queries;return 0;}
extern "C" uint32_t nvIoctl2(uint32_t,uint32_t,void*,const void*,size_t){++sends;return 0;}
extern "C" uint32_t __wrap_nvIoctl2(uint32_t,uint32_t,void*,const void*,size_t);
static unsigned char mem[208],arena[96],vkdev[32000],md[64],ops[88];
alignas(4096) static uint32_t data[4096];
static void Put(void* p,size_t o,uint64_t v){memcpy((char*)p+o,&v,8);}
static uint64_t Addr(void* p){return (uintptr_t)p;}
static int Alloc(void*,void*,uint64_t,uint64_t,uint32_t,void**){assert(false);return -2;}
int main(int argc,char** argv){
 assert(argc==2);bool head=!strcmp(argv[1],"head");
 Put(vkdev,6544,Addr(md));Put(md,0,Addr(ops));Put(md,16,0x10000);Put(md,24,0x10000000);
 for(unsigned i=0;i<11;++i)Put(ops,i*8,Addr((void*)&Alloc));
 Put(md,32,Addr(mem+16));Put(md,40,Addr(mem+16));
 Put(mem,8,Addr(md));Put(mem,16,Addr(md+32));Put(mem,24,Addr(md+32));
 Put(mem,48,4096);Put(mem,56,Addr(mem+104));Put(mem,128,0x20000);Put(mem,144,Addr(arena));
 // Only the first allocation is a driver memory object. Batch storage is not.
 Put(mem,160,Addr(data));Put(mem,168,0x20000);Put(mem,184,4096);arena[57]=1;
 assert(Install(vkdev));Start();
 uint32_t* qmd=data+128;qmd[18]=0x30;qmd[23]=0;qmd[48]=0x20800;data[512]=0x01020304;
 Backing b{};Expect(b,false,0,16);
 data[0]=0x20012000;data[1]=0xc6c0;data[2]=0x200120ad;data[3]=0x20200>>8;
 // Execute the unmodified pinned driver composer and allocator, not a hand-made tail.
 nvkmd_nvgpu_native_arena a{};a.self=&a;a.generation=1;a.cpu_base=Addr(data);a.gpu_base=0x20000;a.length=sizeof(data);a.cursor=4096;a.next_serial=1;a.host_mappable=true;
 nvkmd_nvgpu_native_span span{0x20000,16,false};nvkmd_nvgpu_native_batch batch{};
 assert(nvkmd_nvgpu_native_batch_prepare(&a,&span,1,7,head,&batch)==NVKMD_NVGPU_NATIVE_BATCH_OK);
 assert(!batch.flush_dirty);assert(batch.entry_count==(head?3u:2u));assert(batch.entries[batch.entry_count-1].word_count==9);
 uint32_t entries[6]{};
 for(unsigned i=0;i<batch.entry_count;++i){auto e=batch.entries[i];entries[2*i]=uint32_t(e.gpu_va);entries[2*i+1]=uint32_t(e.gpu_va>>32)|(e.word_count<<10)|0x200;}
 uint32_t control[6]={0,0,batch.entry_count,0,0,0};
 assert(__wrap_nvIoctl2(77,0xc018481b,control,entries,batch.entry_count*8)==0xf601);
 auto stats=Read();assert(stats.error==30&&stats.submits==0&&sends==0&&queries==0);
 const void* code=nullptr;assert(NativeCode(&code)==(head?0u:16u));
 const Event* events;size_t n=Events(&events);bool miss=false,entry=false;
 uint64_t expected=head?batch.entries[0].gpu_va:batch.entries[1].gpu_va;
 for(size_t i=0;i<n;++i){auto e=events[i];if(e.kind==10){assert(e.a==expected&&e.c==1&&e.result==-30);miss=true;}if(e.kind==11){assert(e.a==77&&e.b==batch.entry_count);entry=true;}}
 assert(miss&&entry);Stop();assert(Active());
 assert(__wrap_nvIoctl2(77,0xc018481b,control,entries,batch.entry_count*8)==0xf601&&sends==0);
 assert(nvkmd_nvgpu_native_arena_release(&a,&batch.slice)==NVKMD_NVGPU_NATIVE_ARENA_OK);
 nvkmd_nvgpu_native_arena_finish(&a);
 printf("PASS pinned batch %s: error 30, miss VA 0x%llx, real sends 0, sticky veto, budget unchanged\n",argv[1],(unsigned long long)expected);
}
