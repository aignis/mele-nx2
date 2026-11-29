#include "hooks.h"
#include "arena.h"
#include "arena_abi.h"
extern "C" {
#define _Alignas alignas
#include "nvkmd_nvgpu_native_submit.h"
#undef _Alignas
}
#include <cassert>
#include <cstdint>
#include <cstdio>
#include <cstring>
#include <sys/mman.h>
namespace SlmHooks {void Note(uint64_t,uint64_t,uint64_t,uint64_t,int64_t);}
using namespace SlmHooks;
static_assert(offsetof(nvkmd_nvgpu_native_submit,control)==16&&offsetof(nvkmd_nvgpu_native_submit,entry)==40&&offsetof(nvkmd_nvgpu_gpu_endpoint,sync)==16);
static unsigned sends,queries;
static constexpr uint32_t Producer=123,Target=456;
extern "C" const char* lift_session_build(){assert(false);return "unused";}
extern "C" const char* lift_session_run(){assert(false);return "unused";}
extern "C" int lift_session_fatal_write(const char*,unsigned long){assert(false);return 0;}
extern "C" uint32_t nvIoctl(uint32_t,uint32_t,void*){++queries;return 0;}
extern "C" uint32_t nvIoctl2(uint32_t fd,uint32_t request,void* control,const void* entries,size_t bytes){
 assert(fd==77&&request==0xc018481b&&entries&&bytes==16);
 assert(Active()&&Good()&&Read().submits==1); // Real tap admitted both entries.
 uint32_t count=0,flags=0;memcpy(&count,(char*)control+8,4);memcpy(&flags,(char*)control+12,4);assert(count==2&&flags==6);
 memcpy((char*)control+16,&Producer,4);memcpy((char*)control+20,&Target,4);
 ++sends;return 0; // IPC fixture only. No Horizon IPC or GPU execution in QEMU.
}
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
int main(){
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
 uint32_t* qmd=data+128;qmd[12]=qmd[13]=qmd[14]=1;qmd[18]=0x30|(32u<<16);qmd[19]=0x10001;qmd[23]=0;qmd[48]=0x20800;data[512]=0x01020304;
 Backing b{};Expect(b,false,0,16);
 data[0]=0x20012000;data[1]=0xc6c0;data[2]=0x200120ad;data[3]=0x20200>>8;

 assert(Active()&&Good());const auto baseline=Read();assert(baseline.live==4*1024*1024);
 nvkmd_nvgpu_native_span span{0x20000,16,false};nvkmd_nvgpu_native_batch batch{};
 assert(Take(owner));
 assert(nvkmd_nvgpu_native_batch_prepare(&a,&span,1,7,false,&batch)==NVKMD_NVGPU_NATIVE_BATCH_OK);
 assert(batch.entry_count==2&&!batch.flush_dirty&&batch.entries[1].word_count==9);
 const auto reserved=Read();assert(reserved.live==baseline.live+4096+128&&reserved.error==0);
 nvkmd_nvgpu_gpu_endpoint endpoint{};endpoint.generation=1;endpoint.gpu_fd=77;endpoint.producer_id=Producer;endpoint.sync=(GsvSync*)&identity;endpoint.gpu_fd_ready=true;
 nvkmd_nvgpu_native_submit submit{};
 // The ORIGINAL driver submit function encodes GPFIFO/control, crosses the
 // real tap/observers and validates the fixture's returned producer/target.
 assert(nvkmd_nvgpu_native_submit_once_endpoint(&submit,&endpoint,batch.entries,batch.entry_count,1,6)==NVKMD_NVGPU_SUBMIT_OK);
 assert(submit.attempted&&submit.send_started&&submit.accepted&&submit.result==0&&submit.returned_id==Producer&&submit.returned_target==Target);
 assert(sends==1&&queries==0&&Active()&&Good()&&Read().submits==1);
 const void* captured=nullptr;assert(Matched()&&NativeCode(&captured)==16&&*(const uint32_t*)captured==0x01020304);
 // Reusing the same submit object cannot send twice.
 assert(nvkmd_nvgpu_native_submit_once_endpoint(&submit,&endpoint,batch.entries,batch.entry_count,1,6)==NVKMD_NVGPU_SUBMIT_STATE&&sends==1);
 const auto accepted=Read();assert(accepted.live==reserved.live);
 // The IPC fixture has no GPU work in flight. This retirement tests the real
 // arena/observer accounting; it is NOT evidence of a Horizon fence completion.
 const auto serial=batch.slice.serial;
 assert(nvkmd_nvgpu_native_arena_release(&a,&batch.slice)==NVKMD_NVGPU_NATIVE_ARENA_OK);
 SlmArena::Refresh();const auto retired=Read();assert(retired.live==baseline.live+128&&Good());
 nvkmd_nvgpu_native_arena_finish(&a);const auto finished=Read();assert(finished.live==baseline.live&&finished.peak==reserved.live&&Good());
 Drop(owner);
 const Event* events;size_t n=Events(&events);bool pre=false,allocated=false,admitted=false,returned=false,withdrawn=false;unsigned indices=0;uint64_t withdrawn_bytes=0;
 for(size_t i=0;i<n;++i){auto e=events[i];
  if(e.kind==13&&e.b==serial){assert(!allocated);pre=true;}
  if(e.kind==14&&e.b==serial){assert(pre&&!admitted);allocated=true;}
  if(e.kind==12){assert(e.a==indices++);}
  if(e.kind==5){assert(allocated&&indices==2);admitted=true;}
  if(e.kind==8){assert(admitted&&e.result==0);returned=true;}
  if(e.kind==15)withdrawn_bytes+=e.c;
  if(e.kind==15&&e.b==serial){assert(returned&&e.c==4096);withdrawn=true;}
 }
 assert(pre&&allocated&&admitted&&returned&&withdrawn&&indices==2&&withdrawn_bytes==4096);
 Stop();assert(!Active()&&Good());
 printf("{\"arm\":\"A\",\"slm_bytes\":0,\"lanes\":32,\"groups\":1,\"entries\":2,\"head\":false,\"flush\":false,\"callback_sends\":%u,\"health_queries\":%u,\"submits\":%llu,\"error\":%d,\"baseline\":%llu,\"reserved\":%llu,\"retired\":%llu,\"finished\":%llu,\"peak\":%llu,\"limit\":%llu,\"submit_accepted\":true,\"native_code_fixture\":true,\"ipc_fixture\":true,\"owner_tls_fixture\":true,\"horizon_completion_tested\":false,\"events\":[",sends,queries,(unsigned long long)finished.submits,finished.error,(unsigned long long)baseline.live,(unsigned long long)reserved.live,(unsigned long long)retired.live,(unsigned long long)finished.live,(unsigned long long)finished.peak,(unsigned long long)Limit);
 for(size_t i=0;i<n;++i){auto e=events[i];printf("%s{\"seq\":%llu,\"kind\":%llu,\"a\":%llu,\"b\":%llu,\"c\":%llu,\"result\":%lld}",i?",":"",(unsigned long long)e.seq,(unsigned long long)e.kind,(unsigned long long)e.a,(unsigned long long)e.b,(unsigned long long)e.c,(long long)e.result);}
 puts("]}");return 0;
}
