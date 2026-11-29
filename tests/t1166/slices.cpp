#include "hooks.h"
#include "arena.h"
#include "arena_abi.h"
extern "C" {
#include "nvkmd_nvgpu_native_batch.h"
}
#include <cassert>
#include <cstdint>
#include <cstdio>
#include <cstring>
#include <sys/mman.h>
namespace SlmHooks {void Note(uint64_t,uint64_t,uint64_t,uint64_t,int64_t);}
using namespace SlmHooks;
static unsigned sends,queries;
extern "C" const char* lift_session_build(){assert(false);return "unused";}
extern "C" const char* lift_session_run(){assert(false);return "unused";}
extern "C" int lift_session_fatal_write(const char*,unsigned long){assert(false);return 0;}
extern "C" uint32_t nvIoctl(uint32_t,uint32_t,void*){++queries;return 0;}
extern "C" uint32_t nvIoctl2(uint32_t,uint32_t,void*,const void*,size_t){++sends;return 0;}
extern "C" uint32_t __wrap_nvIoctl2(uint32_t,uint32_t,void*,const void*,size_t);
static unsigned char mem[208],vkdev[32000],md[64],ops[88];
alignas(8) static unsigned char owner[0x6d000],owner_lock[48];
static int identity;
extern "C" const void* slm_test_tls(){return &identity;}
static bool Take(void*){const void* p=&identity;memcpy(owner_lock+32,&p,8);++*(uint32_t*)(owner_lock+40);return true;}
static void Drop(void*){if(!--*(uint32_t*)(owner_lock+40)){const void* p=nullptr;memcpy(owner_lock+32,&p,8);}}

alignas(4096) static uint32_t data[4096];
static void Put(void* p,size_t o,uint64_t v){memcpy((char*)p+o,&v,8);}
static uint64_t Addr(void* p){return (uintptr_t)p;}
static int Alloc(void*,void*,uint64_t,uint64_t,uint32_t,void**){assert(false);return -2;}
int main(int argc,char** argv){
 assert(argc==2);const char* mode=argv[1];bool head=false;
 nvkmd_nvgpu_native_arena a{};a.self=&a;a.owner=(nvkmd_nvgpu_native_device_owner*)owner;a.generation=1;a.cpu_base=Addr(data);a.gpu_base=0x20000;a.length=sizeof(data);a.next_serial=1;a.host_mappable=true;
 Put(owner,0,Addr(owner));Put(owner,0x68000+18312,Addr(owner_lock));owner[0x6c000+1936]=1;
 nvkmd_nvgpu_native_slice initial{};assert(nvkmd_nvgpu_native_arena_alloc_reclaimable(&a,4096,4096,&initial)==NVKMD_NVGPU_NATIVE_ARENA_OK);
 static unsigned char binding[600];
 memcpy(binding,SlmAbi::c1.bytes,SlmAbi::c1.size);memcpy(binding+256,SlmAbi::c2.bytes,SlmAbi::c2.size);memcpy(binding+512,SlmAbi::c3.bytes,SlmAbi::c3.size);
 auto branch=[&](unsigned at,unsigned dest){uint32_t word=0x94000000u|((uint32_t(int(dest)-int(at))>>2)&0x3ffffff);memcpy(binding+at,&word,4);};branch(0x2c,256);branch(0x58,512);
 binding[0]^=1;assert(!SlmArena::Register(&a,binding));binding[0]^=1;
 assert(SlmArena::Register(&a,binding));
 SlmArena::TestRegister(&a,(void*)&Take,(void*)&Drop);
 Put(vkdev,6544,Addr(md));Put(md,0,Addr(ops));Put(md,16,0x10000);Put(md,24,0x10000000);
 for(unsigned i=0;i<11;++i)Put(ops,i*8,Addr((void*)&Alloc));
 Put(md,32,Addr(mem+16));Put(md,40,Addr(mem+16));
 Put(mem,8,Addr(md));Put(mem,16,Addr(md+32));Put(mem,24,Addr(md+32));
 Put(mem,48,4096);Put(mem,56,Addr(mem+104));Put(mem,128,0x20000);Put(mem,144,Addr(&a));
 // Only the first allocation is a driver memory object. Batch storage is not.
 Put(mem,160,Addr(data));Put(mem,168,0x20000);Put(mem,184,4096);
 assert(Install(vkdev));Start();nvkmd_nvgpu_native_arena unknown=a;unknown.self=&unknown;assert(!SlmArena::Register(&unknown,binding));
 uint32_t* qmd=data+128;qmd[18]=0x30;qmd[23]=0;qmd[48]=0x20800;data[512]=0x01020304;
 Backing b{};Expect(b,false,0,16);
 data[0]=0x20012000;data[1]=0xc6c0;data[2]=0x200120ad;data[3]=0x20200>>8;
 // Execute the unmodified pinned driver composer and allocator, not a hand-made tail.

 nvkmd_nvgpu_native_span span{0x20000,16,false};nvkmd_nvgpu_native_batch batch{};
 assert(Take(owner));
 if(!strcmp(mode,"inaccessible_alloc")){a.host_mappable=false;auto cursor=a.cursor,serial=a.next_serial;assert(nvkmd_nvgpu_native_batch_prepare(&a,&span,1,7,head,&batch)==NVKMD_NVGPU_NATIVE_BATCH_ARENA);assert(a.cursor==cursor&&a.next_serial==serial&&Read().error==54&&sends==0);Drop(owner);puts("PASS inaccessible allocation veto before mutation");return 0;}
 if(!strcmp(mode,"ledger")){Fault(30);for(unsigned i=0;i<32770;++i)Note(99,0,0,0,0);assert(Read().error==30&&sends==0);Drop(owner);puts("PASS event exhaustion preserves first sticky error");return 0;}

 if(!strcmp(mode,"budget")||!strcmp(mode,"budget_cpu")){auto before=Read();assert(Admit(Limit-before.live-(!strcmp(mode,"budget")?4095:4160)));auto cursor=a.cursor,serial=a.next_serial;assert(nvkmd_nvgpu_native_batch_prepare(&a,&span,1,7,head,&batch)==NVKMD_NVGPU_NATIVE_BATCH_ARENA);assert(a.cursor==cursor&&a.next_serial==serial&&Read().error==1&&sends==0);Drop(owner);puts("PASS budget rejected before arena mutation and IPC");return 0;}
 if(!strcmp(mode,"huge")){nvkmd_nvgpu_native_slice out{};auto cursor=a.cursor,serial=a.next_serial;assert(nvkmd_nvgpu_native_arena_alloc_reclaimable(&a,Limit+4096,4096,&out)==NVKMD_NVGPU_NATIVE_ARENA_HOST_MEMORY);assert(a.cursor==cursor&&a.next_serial==serial&&Read().error==1&&sends==0);Drop(owner);puts("PASS excessive direct reservation denied before mutation");return 0;}
 auto before=Read().live;
 if(!strcmp(mode,"split")){nvkmd_nvgpu_native_slice large{},split{};assert(nvkmd_nvgpu_native_arena_alloc_reclaimable(&a,12288,4096,&large)==NVKMD_NVGPU_NATIVE_ARENA_OK);assert(nvkmd_nvgpu_native_arena_release(&a,&large)==NVKMD_NVGPU_NATIVE_ARENA_OK);SlmArena::Refresh();assert(nvkmd_nvgpu_native_arena_alloc_reclaimable(&a,4096,8192,&split)==NVKMD_NVGPU_NATIVE_ARENA_OK);assert(split.offset==8192);assert(nvkmd_nvgpu_native_arena_release(&a,&split)==NVKMD_NVGPU_NATIVE_ARENA_OK);SlmArena::Refresh();assert(Good());before=Read().live;}

 assert(nvkmd_nvgpu_native_batch_prepare(&a,&span,1,7,head,&batch)==NVKMD_NVGPU_NATIVE_BATCH_OK);
 assert(batch.entry_count==2&&!batch.flush_dirty&&batch.entries[1].word_count==9);
 assert(Read().live>=before+batch.slice.length);
 if(!strcmp(mode,"freed")){assert(nvkmd_nvgpu_native_arena_release(&a,&batch.slice)==NVKMD_NVGPU_NATIVE_ARENA_OK);SlmArena::Refresh();assert(Read().live<before+batch.slice.length);}
 if(!strcmp(mode,"generation"))++a.generation;
 if(!strcmp(mode,"inaccessible"))a.host_mappable=false;
 if(!strcmp(mode,"excess")){batch.entries[1].word_count=1025;assert(!mprotect((char*)data+8192,4096,PROT_NONE));}
 if(!strcmp(mode,"freed")||!strcmp(mode,"inaccessible"))assert(!mprotect((char*)data+4096,4096,PROT_NONE));
 if(!strcmp(mode,"serial"))*(uint64_t*)((char*)a.live_records+16)+=100;
 bool unlocked=!strcmp(mode,"unlocked");if(unlocked)Drop(owner);


 uint32_t entries[6]{};
 for(unsigned i=0;i<batch.entry_count;++i){auto e=batch.entries[i];entries[2*i]=uint32_t(e.gpu_va);entries[2*i+1]=uint32_t(e.gpu_va>>32)|(e.word_count<<10)|0x200;}
 uint32_t control[6]={0,0,batch.entry_count,0,0,0};

 bool success=!strcmp(mode,"valid")||!strcmp(mode,"reused")||!strcmp(mode,"split");
 auto rc=__wrap_nvIoctl2(77,0xc018481b,control,entries,batch.entry_count*8);
 assert(rc==(success?0u:0xf601u));assert(sends==unsigned(success)&&queries==0);
 const Event* events;size_t n=Events(&events);bool prior=false,allocated=false,index=false;
 for(size_t i=0;i<n;++i){auto e=events[i];if(e.kind==13){prior=true;}if(e.kind==14){assert(prior);allocated=true;}if(e.kind==12&&e.a==1){assert(e.b==batch.entries[1].gpu_va);index=true;}}
 assert(prior&&allocated);
 if(success){assert(index&&Good()&&Read().submits==1);const void* code=nullptr;assert(NativeCode(&code)==16);assert(nvkmd_nvgpu_native_arena_release(&a,&batch.slice)==NVKMD_NVGPU_NATIVE_ARENA_OK);SlmArena::Refresh();assert(Good()&&Read().live<before+batch.slice.length);
  if(!strcmp(mode,"reused")){auto serial=batch.slice.serial;nvkmd_nvgpu_native_batch next{};assert(nvkmd_nvgpu_native_batch_prepare(&a,&span,1,8,false,&next)==NVKMD_NVGPU_NATIVE_BATCH_OK);assert(next.slice.serial!=serial&&next.slice.gpu==batch.slice.gpu);assert(nvkmd_nvgpu_native_arena_release(&a,&next.slice)==NVKMD_NVGPU_NATIVE_ARENA_OK);SlmArena::Refresh();assert(Good());}
 }else{assert(!Good()&&Read().submits==0);Stop();assert(Active());assert(__wrap_nvIoctl2(77,0xc018481b,control,entries,batch.entry_count*8)==0xf601&&sends==0);}
 if(!unlocked)Drop(owner);printf("PASS %s, sends=%u error=%d budget=%llu\n",mode,sends,Read().error,(unsigned long long)Read().live);return 0;
}
