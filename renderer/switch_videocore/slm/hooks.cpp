#include "hooks.h"
#include "arena.h"
#include <atomic>
#include <cstring>
#include <limits>
#ifdef __SWITCH__
#include <switch.h>
#endif
namespace SlmHooks {
// Exact 06d7dbdf AArch64 ABI. Verified by the build's pinned section hashes.
// Offsets are additionally checked against object instructions by tests/t1149/build.py.
struct Dev;
struct Mem;
using Alloc=int(*)(Dev*,void*,uint64_t,uint64_t,uint32_t,Mem**);
using Tiled=int(*)(Dev*,void*,uint64_t,uint64_t,uint8_t,uint16_t,uint32_t,Mem**);
using Import=int(*)(Dev*,void*,int,Mem**);
using Host=int(*)(Dev*,void*,void*,uint64_t,uint32_t,Mem**);
using Va=int(*)(Dev*,void*,uint32_t,uint8_t,uint64_t,uint64_t,uint64_t,void**);
using Ctx=int(*)(Dev*,void*,uint32_t,void**);
struct Ops { void(*destroy)(Dev*);uint64_t(*timestamp)(Dev*);int(*read_timestamp)(Dev*,uint64_t*);int(*fd)(Dev*);Alloc alloc;Tiled tiled;Import import;Host host;bool(*importable)(Dev*,const void*);Va va;Ctx ctx; };
struct Dev { const Ops* ops;void* pdev;uint64_t start,end;void* next;void* prev; };
struct Mem { void* ops;Dev* dev;void* next;void* prev;uint32_t refs,flags,alignment,pad;uint64_t size;void* va; };
static_assert(offsetof(Ops,alloc)==32&&sizeof(Ops)==88&&offsetof(Mem,va)==56);
struct Record { void* p;uint64_t bytes; };
static Record allocations[16384];
static Record gpu_allocations[1024];
struct Mapping { void* mem;uint64_t cpu,gpu,size; };
static Mapping mappings[4096];
static Event events[32768];
static std::atomic_flag lock=ATOMIC_FLAG_INIT;
static std::atomic<bool> active{false};
static std::atomic<int> error{0};
static Stats stats;
static void* device;
static Dev* md;
static const Ops* original;
static Ops hooked;
static Backing expected;
static bool require_backing,expect_ready,matched;
static uint32_t expected_slm,code_bytes,qmd_copy[64];
static uint8_t code_copy[128*1024];
static size_t copied_code;
static uint64_t Clock(){
#ifdef __SWITCH__
 return armGetSystemTick();
#else
 return 0;
#endif
}
struct Guard { uint64_t start;Guard():start(Clock()){while(lock.test_and_set(std::memory_order_acquire)){} }~Guard(){stats.ticks+=Clock()-start;lock.clear(std::memory_order_release);} };
static void EventLocked(uint64_t kind,uint64_t a,uint64_t b,uint64_t c,int64_t r){
 if(stats.events>=32768){Fault(90);return;}uint64_t i=stats.events++;events[i]={i+1,kind,a,b,c,r};
}
void Fault(int code){int zero=0;error.compare_exchange_strong(zero,code);}
void Note(uint64_t k,uint64_t a,uint64_t b,uint64_t c,int64_t r){Guard g;EventLocked(k,a,b,c,r);}
void Withdraw(uint64_t bytes){Guard g;if(bytes>stats.live){Fault(60);return;}stats.live-=bytes;}
bool Active(){return active.load(std::memory_order_relaxed);}
bool Good(){return error.load(std::memory_order_acquire)==0;}
bool Admit(uint64_t bytes){
 if(!active.load(std::memory_order_relaxed))return true;
 Guard g;if(!Good()||bytes>Limit||stats.live>Limit-bytes){++stats.rejected;Fault(1);EventLocked(1,bytes,stats.live,Limit,-2);return false;}
 stats.live+=bytes;if(stats.live>stats.peak)stats.peak=stats.live;return true;
}
void Allocated(void* p,uint64_t bytes){
 if(!active.load(std::memory_order_relaxed))return;Guard g;
 if(!p){stats.live-=bytes;Fault(2);EventLocked(2,0,bytes,stats.live,-1);return;}
 for(auto& r:allocations)if(!r.p){r={p,bytes};++stats.allocs;EventLocked(2,(uintptr_t)p,bytes,stats.live,0);return;}
 Fault(3);EventLocked(2,(uintptr_t)p,bytes,stats.live,-3);
}
void Freed(void* p){
 if(!active.load(std::memory_order_relaxed)||!p)return;
#if defined(__SWITCH__) || defined(SLM_ARENA_TEST)
 SlmArena::Freed(p);
#endif
 Guard g;
 for(auto& m:mappings)if(m.mem==p)m={};
 for(auto& r:gpu_allocations)if(r.p==p){stats.live-=r.bytes;EventLocked(7,(uintptr_t)p,r.bytes,stats.live,0);r={};break;}
 for(auto& r:allocations)if(r.p==p){stats.live-=r.bytes;++stats.frees;EventLocked(3,(uintptr_t)p,r.bytes,stats.live,0);r={};return;}
 // A pre-window allocation is allowed to be freed. It never reduced this window's budget.
 EventLocked(3,(uintptr_t)p,0,stats.live,0);
}
static uint64_t GpuCharge(uint64_t size){if(size>Limit-8191){Fault(1);return 0;}return (size+8191)&~uint64_t(8191);}
static void GpuRecorded(void* p,uint64_t charge,int result){
 Guard g;if(result||!p){stats.live-=charge;Fault(10);return;}
 for(auto& r:gpu_allocations)if(!r.p){r={p,charge};return;}Fault(3);
}
static void RememberLocked(Mem* mem){
 if(!mem||mem->va!=(char*)mem+104)return;
 void* arena=nullptr;std::memcpy(&arena,(char*)mem+144,8);
 if(!arena||!*((uint8_t*)arena+57))return; // Never read GPU-cached arenas.

#if defined(__SWITCH__)
 if(!SlmArena::Register(arena,*(void**)mem->ops)){Fault(61);return;}
#endif
 Mapping m{};m.mem=mem;std::memcpy(&m.cpu,(char*)mem+160,8);std::memcpy(&m.gpu,(char*)mem+168,8);std::memcpy(&m.size,(char*)mem+184,8);
 for(auto& entry:mappings)if(!entry.mem||entry.mem==mem){entry=m;EventLocked(9,m.gpu,m.size,m.cpu,0);return;}Fault(38);
}
static void MemResult(Mem* mem,uint64_t size,int r){
 Guard g;if(r||!mem){Fault(10);EventLocked(4,(uintptr_t)mem,size,0,r?r:-1);return;}
 if(mem->dev!=md||mem->size<size){Fault(11);return;}
 RememberLocked(mem);EventLocked(4,(uintptr_t)mem,size,mem->size,r);
}
static int AllocHook(Dev* d,void* l,uint64_t s,uint64_t a,uint32_t f,Mem** m){
 auto charge=GpuCharge(s);if(!charge||!Admit(charge))return -2;
 int r=original->alloc(d,l,s,a,f,m);GpuRecorded(r?nullptr:*m,charge,r);MemResult(r?nullptr:*m,s,r);return r;
}
static int TiledHook(Dev*,void*,uint64_t,uint64_t,uint8_t,uint16_t,uint32_t,Mem**){Fault(14);return -8;}
static int ImportHook(Dev*,void*,int,Mem**){Fault(14);return -8;}
static int HostHook(Dev*,void*,void*,uint64_t,uint32_t,Mem**){Fault(14);return -8;}
static int VaHook(Dev* d,void* l,uint32_t f,uint8_t k,uint64_t s,uint64_t a,uint64_t fixed,void** v){
 auto charge=GpuCharge(s);if(!charge||!Admit(charge))return -2;
 int r=original->va(d,l,f,k,s,a,fixed,v);GpuRecorded(r?nullptr:*v,charge,r);if(r)Fault(12);return r;
}
static int CtxHook(Dev*,void*,uint32_t,void**){Fault(14);return -8;}
bool Install(void* vkdevice){
 if(device||!vkdevice)return false;device=vkdevice;
 std::memcpy(&md,(char*)device+6544,sizeof(md));
 if(!md||!md->ops||md->start>=md->end){Fault(20);return false;}
 original=md->ops;hooked=*original;
 if(!original->alloc||!original->tiled||!original->va||!original->ctx){Fault(21);return false;}
 hooked.alloc=AllocHook;hooked.tiled=TiledHook;hooked.va=VaHook;hooked.ctx=CtxHook;
 if(original->host)hooked.host=HostHook;if(original->import)hooked.import=ImportHook;
 // Initialization boundary only: no guest or concurrent Vulkan API calls are permitted.
 // Keep a CPU shadow of geometry. Production resolution checks live records
 // only while the original owner lock is held; shadow entries grant no access.
 auto head=&md->next;void* link=md->next;unsigned count=0;
 while(link!=head&&count++<16384){
  auto mem=(Mem*)((char*)link-16);void* next=nullptr;std::memcpy(&next,link,8);
  if(mem->dev!=md){Fault(24);return false;}RememberLocked(mem);link=next;
 }
 if(link!=head){Fault(25);return false;}
 md->ops=&hooked;return Good();
}
void Start(){
#if defined(__SWITCH__) || defined(SLM_ARENA_TEST)
 SlmArena::Start();
#endif
 stats.live=stats.peak=4ull*1024*1024;active.store(true,std::memory_order_release);
}
void Stop(){if(Active()&&!Good())return;active.store(false,std::memory_order_release);if(md&&original)md->ops=original;}
Stats Read(){Guard g;auto r=stats;r.error=error.load();return r;}
size_t Events(const Event** out){*out=events;return stats.events;}
Backing Snapshot(){
 Backing b{};if(!device){Fault(22);return b;}
 auto area=(char*)device+31296;Mem* mem=nullptr;std::memcpy(&mem,area+24,8);
 uint32_t warp=0,tpc=0;std::memcpy(&warp,area+32,4);std::memcpy(&tpc,area+36,4);
 b.mem=(uintptr_t)mem;b.per_warp=warp;b.per_tpc=tpc;
 if(mem){if(mem->dev!=md||!mem->va){Fault(23);return b;}
 b.size=mem->size;std::memcpy(&b.va,(char*)mem->va+24,8);}
 return b;
}
void Expect(const Backing& b,bool require,uint32_t slm,uint32_t bytes){expected=b;require_backing=require;matched=false;copied_code=0;expected_slm=(slm+15)&~15u;code_bytes=bytes;expect_ready=true;}
bool Matched(){return matched&&Good();}
size_t NativeCode(const void** out){*out=code_copy;return copied_code;}
const uint32_t* Qmd(){return qmd_copy;}
// Resolve only native CPU-accessible live slices, including direct batch storage.
// The owner-serialized live-record contract is authoritative on the target.
static const uint32_t* Resolve(uint64_t va,uint64_t bytes,uint64_t scope){
#if defined(__SWITCH__) || defined(SLM_ARENA_TEST)
 // Every read, including normal memory, requires a current live record under
 // the owner's serialization. A stale CPU shadow never grants access.
 if(auto p=SlmArena::Resolve(va,bytes))return p;
#else
 {Guard g;
 for(const auto& m:mappings)if(m.mem&&m.gpu<=va&&va-m.gpu<=m.size&&bytes<=m.size-(va-m.gpu))
   return (const uint32_t*)(uintptr_t)(m.cpu+va-m.gpu);
 }
#endif
 Note(10,va,bytes,scope,-30);Fault(30);return nullptr;
}
struct Channel { bool used;uint32_t fd;uint64_t addr,tpc;uint32_t sub=~0u,op,method,pending_sub,count; };
static Channel channels[8];
static std::atomic_flag parsing=ATOMIC_FLAG_INIT;
static bool DispatchMethod(uint32_t method,uint32_t value,uint32_t sub,Channel* current){
 auto& seen_addr=current->addr;auto& seen_tpc=current->tpc;auto& compute_subchannel=current->sub;
 if(method==0){if((value&0xffff)==0xc6c0)compute_subchannel=sub;else if(compute_subchannel==sub)compute_subchannel=~0u;return true;}
 if(sub!=compute_subchannel){if(expect_ready&&method==0x2b4){Fault(47);return false;}return true;}
 if(method==0x790)seen_addr=(seen_addr&0xffffffffu)|(uint64_t(value)<<32);
 if(method==0x794)seen_addr=(seen_addr&0xffffffff00000000ull)|value;
 if(method==0x2e4)seen_tpc=(seen_tpc&0xffffffffu)|(uint64_t(value)<<32);
 if(method==0x2e8)seen_tpc=(seen_tpc&0xffffffff00000000ull)|value;
 if(method==0x2b4){
   auto q=Resolve(uint64_t(value)<<8,256,2);if(!q)return false;
   // Ampere QMD V03_00, verified by clc6c0qmd.h and NAK's version selection.
   uint32_t low=q[23]&0xffffff,high=q[50]&0xffffff;
   if(expect_ready){
     if(((q[18]>>4)&15)!=3||(q[18]&15)!=0||low!=expected_slm||high){Fault(36);return false;}
     std::memcpy(qmd_copy,q,256);
     uint64_t program=q[48]|(uint64_t(q[49]&0x1ffff)<<32);
     if(!code_bytes||code_bytes>sizeof(code_copy)){Fault(37);return false;}
     auto code=Resolve(program,code_bytes,3);if(!code)return false;
     std::memcpy(code_copy,code,code_bytes);copied_code=code_bytes;matched=true;
   }
   Guard g;EventLocked(6,uint64_t(value)<<8,(uint64_t(high)<<32)|low,seen_addr,0);
   if(expect_ready&&require_backing&&(!low||seen_addr!=expected.va||seen_tpc!=expected.per_tpc)){Fault(31);return false;}
 }
 return Good();
}
bool BeforeSubmit(uint32_t request,const void* control,const void* entries,size_t bytes,uint32_t fd){
 if(!active.load(std::memory_order_relaxed))return true;
 if(!Good())return false;
 if(request!=0xc018481b){Fault(32);return false;}
 if(!control||!entries||!bytes||bytes%8||bytes>512*8){Fault(33);return false;}
 uint32_t count=0;std::memcpy(&count,(const char*)control+8,4);if(count!=bytes/8){Fault(33);return false;}
 {Guard g;EventLocked(11,fd,count,request,0);}
 Channel* current=nullptr;
 if(parsing.test_and_set(std::memory_order_acquire)){Fault(46);return false;}
 struct ParseExit {~ParseExit(){parsing.clear(std::memory_order_release);}} parse_exit;
 {Guard g;for(auto& c:channels)if(c.used&&c.fd==fd){current=&c;break;}
 if(!current)for(auto& c:channels)if(!c.used){c.used=true;c.fd=fd;current=&c;break;}}
 if(!current){Fault(45);return false;}
 auto& pending_op=current->op;auto& pending_method=current->method;auto& pending_sub=current->pending_sub;auto& pending_count=current->count;
 auto& seen_addr=current->addr;
 auto e=(const uint32_t*)entries;
 for(size_t i=0;i<bytes/4;i+=2){
   uint64_t va=uint64_t(e[i]&~3u)|(uint64_t(e[i+1]&0xff)<<32);
   uint32_t count=(e[i+1]>>10)&0x1fffff;Note(12,i/2,va,uint64_t(count)*4,0);auto p=Resolve(va,uint64_t(count)*4,1);if(!p)return false;
   for(uint32_t j=0;j<count;++j){uint32_t w=p[j];
     if(pending_count){if(!DispatchMethod(pending_method,w,pending_sub,current))return false;
       --pending_count;if(pending_op==1||pending_op==5){
         // op 5 increments exactly once, then becomes non-incrementing.
         if(pending_op==1)pending_method+=4;else{pending_method+=4;pending_op=3;}
       }continue;}
     if(!w)continue;uint32_t op=w>>29,method=(w&0x1fff)*4,sub=(w>>13)&7,n=(w>>16)&0x1fff;
     if(op==4){if(!DispatchMethod(method,n,sub,current))return false;continue;}
     if(op!=1&&op!=3&&op!=5){Fault(34);return false;}
     pending_op=op;pending_method=method;pending_sub=sub;pending_count=n;
   }
 }
 if(pending_count){Fault(39);return false;}
 {Guard g;++stats.submits;EventLocked(5,bytes,fd,seen_addr,0);}return Good();
}
void AfterSubmit(uint32_t result){if(active.load(std::memory_order_relaxed)){Guard g;EventLocked(8,result,0,0,result);if(result)Fault(35);}}
}
