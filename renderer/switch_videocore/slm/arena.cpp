#include "arena.h"
#include "arena_abi.h"
#include "hooks.h"
#include <cstring>
#include <atomic>
#ifdef __SWITCH__
#include <switch.h>
extern "C" char __start__[],__bss_start__[];
#elif defined(SLM_ARENA_TEST)
extern "C" char __executable_start[],_end[];
extern "C" const void* slm_test_tls();
#endif
namespace SlmHooks {
void Withdraw(uint64_t bytes);
void Note(uint64_t kind,uint64_t a,uint64_t b,uint64_t c,int64_t result);
}
namespace SlmArena {
struct Live {uint64_t offset,length,serial;bool pinned,released;uint8_t pad[6];Live* next;};
struct Arena {void* self;void* owner;uint64_t generation,cpu,gpu,length,cursor;uint8_t coherent,host,cached,poisoned,retiring,pad[3];uint64_t serial,reused;Live* live;Live* free;};
static_assert(sizeof(Live)==40&&offsetof(Live,next)==32&&sizeof(Arena)==96&&offsetof(Arena,live)==80);
struct Known {Arena* arena;uint64_t generation;};
struct Slice {Live* record;Arena* arena;uint64_t generation,serial,bytes;bool committed,charged;};
static Known known[64];static Slice slices[4096];
static void* owner;static bool(*take)(void*);static void(*drop)(void*);
static constexpr size_t OwnerLockOffset=0x68000+18312,OwnerReadyOffset=0x6c000+1936;
static const void* Self(){
#ifdef __SWITCH__
 return armGetTls();
#elif defined(SLM_ARENA_TEST)
 return slm_test_tls();
#else
 return nullptr;
#endif
}
static bool InCode(const void* p,size_t bytes){
#if defined(__SWITCH__)
 auto begin=(uintptr_t)__start__,end=(uintptr_t)__bss_start__;
#elif defined(SLM_ARENA_TEST)
 auto begin=(uintptr_t)__executable_start,end=(uintptr_t)_end;
#else
 return false;
#endif
#if defined(__SWITCH__) || defined(SLM_ARENA_TEST)
 auto at=(uintptr_t)p;return at>=begin&&at<=end&&bytes<=end-at;
#endif
}
static bool Matches(const void* p,const SlmAbi::Code& c){
 if(!InCode(p,c.size))return false;
 auto b=(const uint8_t*)p;
 for(unsigned i=0;i<c.size;++i){bool skip=false;for(unsigned j=0;j<c.count;++j)if(i>=c.skips[j]&&i<c.skips[j]+4){skip=true;break;}if(!skip&&b[i]!=c.bytes[i])return false;}
 return true;
}
static void* Branch(const void* p){uint32_t v;memcpy(&v,p,4);if((v&0xfc000000)!=0x94000000)return nullptr;int64_t offset=int64_t(int32_t(v<<6))>>4;return (char*)p+offset;}
static bool Held(){
 if(!owner||!*(uint8_t*)((char*)owner+OwnerReadyOffset))return false;
 void* lock=nullptr;memcpy(&lock,(char*)owner+OwnerLockOffset,8);if(!lock)return false;
 // These atomic holder/depth offsets are pinned by the actual owner_lock section.
 auto holder=(std::atomic<const void*>*)((char*)lock+32);
 return Self()&&holder->load(std::memory_order_relaxed)==Self()&&*(uint32_t*)((char*)lock+40)>0;
}
static bool KnownArena(Arena* a){for(auto& k:known)if(k.arena==a)return a->self==a&&a->owner==owner&&a->generation==k.generation;return false;}
static bool Geometry(Arena* a,Live* p){return KnownArena(a)&&a->host&&!a->poisoned&&!a->retiring&&a->cpu&&a->gpu&&a->length&&a->cursor<=a->length&&p->serial&&p->serial<a->serial&&!p->released&&p->length&&p->offset<=a->cursor&&p->length<=a->cursor-p->offset&&p->offset<=UINT64_MAX-a->cpu&&p->length<=UINT64_MAX-a->cpu-p->offset&&p->offset<=UINT64_MAX-a->gpu&&p->length<=UINT64_MAX-a->gpu-p->offset;}
static Live* Find(Arena* a,Live* key){unsigned n=0;for(auto p=a->live;p;p=p->next){if(++n>16384){SlmHooks::Fault(55);return nullptr;}if(p==key)return p;}return nullptr;}
static void Retire(Slice& s){if(s.charged)SlmHooks::Withdraw(s.bytes);SlmHooks::Note(15,(uintptr_t)s.record,s.serial,s.charged?s.bytes:0,0);s={};}
static void Sync(){
 if(!Held()){SlmHooks::Fault(54);return;}
 for(auto& s:slices)if(s.record){
  if(!KnownArena(s.arena)){SlmHooks::Fault(56);return;}
  auto live=Find(s.arena,s.record);
  if(live&&live->serial==s.serial){if(!Geometry(s.arena,live)||live->length!=s.bytes){SlmHooks::Fault(57);return;}s.committed=true;}
  else if(s.committed||s.arena->serial>s.serial)Retire(s);
 }
}
bool Register(void* raw,void* mem_free){
 auto a=(Arena*)raw;if(!a||a->self!=a||!a->owner)return false;
 void* self=nullptr;memcpy(&self,a->owner,8);if(self!=a->owner)return false;
 if(owner&&owner!=a->owner)return false;
 if(!take){
  if(!Matches(mem_free,SlmAbi::c1))return false;
  auto l=Branch((char*)mem_free+0x2c),u=Branch((char*)mem_free+0x58);
  if(!Matches(l,SlmAbi::c2)||!Matches(u,SlmAbi::c3))return false;
  take=(bool(*)(void*))l;drop=(void(*)(void*))u;owner=a->owner;
 }
 for(auto& k:known)if(k.arena==a)return k.generation==a->generation;
 if(SlmHooks::Active())return false; // Frozen inventory; runtime callbacks never extend it.
 for(auto& k:known)if(!k.arena){k={a,a->generation};return true;}return false;
}
#ifdef SLM_ARENA_TEST
void TestRegister(void* raw,void* l,void* u){auto a=(Arena*)raw;owner=a->owner;take=(bool(*)(void*))l;drop=(void(*)(void*))u;known[0]={a,a->generation};}
#endif
void Start(){
 if(!owner||!take||!drop||!take(owner)){SlmHooks::Fault(54);return;}
 // Freeze pre-window reservations by generation and serial, without charging
 // pre-existing bytes. Never register the unused remainder of any arena.
 for(auto& k:known)if(k.arena&&k.arena->host){unsigned n=0;for(auto p=k.arena->live;p;p=p->next){
  if(++n>16384||!Geometry(k.arena,p)){SlmHooks::Fault(57);break;}
  bool inserted=false;for(auto& s:slices)if(!s.record){s={p,k.arena,k.generation,p->serial,p->length,true,false};inserted=true;break;}
  if(!inserted){SlmHooks::Fault(58);break;}
 }}
 drop(owner);
}
void Refresh(){if(!SlmHooks::Good()||!owner)return;if(!take||!drop||!take(owner)){SlmHooks::Fault(54);return;}Sync();drop(owner);}
int BeforeMalloc(size_t bytes,const void* stack,const void* pc){
 if(!SlmHooks::Active())return 0;
 if(!SlmHooks::Good())return -1;
 if(bytes!=40)return 0;
 const auto ret=(uintptr_t)pc;unsigned offset=0;
 if(ret>=0x118&&Matches((void*)(ret-0x118),SlmAbi::c0))offset=0x118;
 else if(ret>=0x1ac&&Matches((void*)(ret-0x1ac),SlmAbi::c0))offset=0x1ac;
 else return 0; // Includes the optional free-list tail, which owns no live slice.
 Arena* a=nullptr;uint64_t length=0;
 memcpy(&a,(char*)stack+(offset==0x118?16:64),8);
 memcpy(&length,(char*)stack+(offset==0x118?40:32),8);
 if(!KnownArena(a)||!Held()||!a->host||a->poisoned||a->retiring){SlmHooks::Fault(54);return -1;}
 Sync();if(!SlmHooks::Good())return -1;
 if(!length||length>UINT64_MAX-4095){SlmHooks::Fault(59);return -1;}
 auto charge=(length+4095)&~uint64_t(4095);
 for(unsigned i=0;i<4096;++i)if(!slices[i].record){
  if(!SlmHooks::Admit(charge))return -1;
  // Reserved BEFORE real malloc and before the driver mutates cursor/live_records.
  slices[i]={nullptr,a,a->generation,a->serial,charge,false,true};
  SlmHooks::Note(13,(uintptr_t)a,a->serial,charge,0);return int(i+1);
 }
 SlmHooks::Fault(58);return -1;
}
void AfterMalloc(int token,void* p){if(token<=0)return;auto& s=slices[token-1];if(!p){SlmHooks::Withdraw(s.bytes);s={};return;}s.record=(Live*)p;SlmHooks::Note(14,(uintptr_t)p,s.serial,s.bytes,0);}
void Freed(void* p){if(!Held())return;for(auto& s:slices)if(s.record==p){Retire(s);return;}}
const uint32_t* Resolve(uint64_t va,uint64_t bytes){
 if(!Held()){SlmHooks::Fault(54);return nullptr;}
 Sync();if(!SlmHooks::Good())return nullptr;
 for(auto& s:slices)if(s.record&&s.committed){auto p=Find(s.arena,s.record);if(!p||p->serial!=s.serial||s.generation!=s.arena->generation||!Geometry(s.arena,p))continue;
  auto gpu=s.arena->gpu+p->offset;if(va>=gpu&&va-gpu<=p->length&&bytes<=p->length-(va-gpu)){
   SlmHooks::Note(16,va,bytes,s.serial,0);return (const uint32_t*)(uintptr_t)(s.arena->cpu+p->offset+va-gpu);
  }
 }
 return nullptr;
}
}
