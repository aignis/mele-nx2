from pathlib import Path
import subprocess,json
R=Path(__file__).resolve().parent
O=Path('/mnt/v/masseffect/me1-sw2/out/cached-upload-on133')
T=Path('/tmp/me1-build/t1690');T.mkdir(parents=True,exist_ok=True)
def function(text,name):
 a=text.index(name); a=text.rfind('\n',0,a)+1; b=text.index('{',a);depth=1;i=b+1
 while depth:
  depth += (text[i]=='{')-(text[i]=='}');i+=1
 return text[a:i]
b=(R/'source/buffer.cpp').read_text();u=(R/'source/buffer_cache.cpp').read_text()
preamble=r"""
#include <cassert>
#include <cstdio>
#include <cstring>
#include <vector>
#include <span>
#include <optional>
#include <memory>
#include <unordered_map>
#include <functional>
#include <algorithm>
#include <utility>
#include <string>
#include "cached_upload1690.h"
using u8=unsigned char;using u64=uint64_t;using u32=uint32_t;using VAddr=u64;
#define ASSERT(x) assert(x)
#define ASSERT_MSG(x,...) assert(x)
#define VK_SUCCESS 0
#define VK_WHOLE_SIZE UINT64_MAX
#define VK_NULL_HANDLE 0
namespace vk { using Buffer=int; enum class BufferUsageFlagBits {eTransferSrc}; struct BufferCopy{u64 srcOffset,dstOffset,size;}; }
std::vector<std::string> events; int allocations=0,flushes=0;bool coherent=false;
namespace Common {template<class T>T AlignUp(T x,T a){return (x+a-1)&~(a-1);}}
struct Instance {u64 NonCoherentAtomSize() const{return 64;}int GetAllocator()const{return 1;}};
struct Scheduler {u64 tick=1,done=0;std::vector<u64> waits;u64 CurrentTick(){return tick;}Scheduler* GetMasterSemaphore(){return this;}u64 KnownGpuTick(){return done;}bool IsFree(u64 t){return t<=done;}void Wait(u64 t){assert(t!=UINT64_MAX);waits.push_back(t);done=std::max(done,t);}};
namespace Blackbox116 {template<class...T>void Life(T...){} int Id(int i){return i;}}
namespace T31 {inline u64 staging_peak{},device_peak{},fallback{};void Peak(u64&,u64){}}
namespace T292 {template<class...T>void Touch(T...){} }
namespace T1285 {inline bool enabled=false;}
namespace Candidate115 {
inline bool a=false,preparing=false;inline u64 rotations=0;
struct Preparation {std::vector<std::pair<void*,void(*)(void*,u64)>> tracked;void Track(void* p,void(*f)(void*,u64)){tracked.push_back({p,f});}};
inline Preparation context;inline Preparation* preparation=&context;
inline std::vector<std::function<void()>> retired;
inline bool Preparing(Scheduler*){return preparing;}
template<class F> void Retire(Scheduler&,F f){auto box=std::make_shared<F>(std::move(f));retired.push_back([box]{(*box)();});}
}
int vmaFlushAllocation(int,int,u64 off,u64 size){assert(off%64==0);assert(size==VK_WHOLE_SIZE || size%64==0);++flushes;events.push_back("flush");return 0;}
int vmaInvalidateAllocation(int,int,u64,u64){assert(false);return 0;}
namespace VideoCore {
enum class MemoryUsage {DeviceLocal,Upload,Download,Stream,CachedUpload1690};
constexpr int AllFlags=0;
struct Buffer {
 Instance const* instance;Scheduler* scheduler;MemoryUsage usage;u64 size_bytes,cpu_addr;bool is_coherent;int id;
 struct {int allocation;}buffer;
 std::vector<u8> storage;std::span<u8> mapped_data;
 Buffer(Instance const&i,Scheduler&s,MemoryUsage u,VAddr addr,int,u64 bytes):instance(&i),scheduler(&s),usage(u),size_bytes(bytes),cpu_addr(addr),is_coherent(coherent),id(++allocations),buffer{id},storage(bytes),mapped_data(storage){}
 Buffer(Instance const&i,Scheduler&s,MemoryUsage u,VAddr addr,vk::BufferUsageFlagBits,u64 bytes):Buffer(i,s,u,addr,0,bytes){}
 Buffer(Buffer&&)=default;Buffer&operator=(Buffer&&)=default;int Handle()const{return id;}VAddr CpuAddr()const{return cpu_addr;}
};
struct StreamBuffer:Buffer {
 struct Watch{u64 tick{},upper_bound{};};u64 offset{},mapped_size{};std::vector<Watch>current_watches,previous_watches;size_t current_watch_cursor{},wait_cursor{};u64 wait_bound{};std::optional<size_t>invalidation_mark;
 StreamBuffer(Instance const&i,Scheduler&s,MemoryUsage u,u64 n):Buffer(i,s,u,0,0,n),current_watches(16),previous_watches(16){}
 std::pair<u8*,u64>Map(u64,u64=0,bool=true);void Commit();void CommitTick(u64);void CommitSnapshot();void SealSnapshots(u64);void Seal115(u64);void Rotate115();bool WaitPendingOperations(u64,bool);void ReserveWatches(std::vector<Watch>&,size_t);
};
constexpr size_t WATCHES_RESERVE_CHUNK=16;
struct Memory { std::vector<u8> guest=std::vector<u8>(32*1024*1024,0x53); void CopySparseMemory(u64 addr,u8* p,u64 n){events.push_back("copy");std::memcpy(p,guest.data()+addr,n);} };
struct Scanner {void OnUploadStaged(u64,const u8*p,u64 n){assert(n && p[0]==0x53 && p[n-1]==0x53);events.push_back("hash");}};
struct BufferCache {
 Instance instance;Scheduler scheduler;Memory mem;Memory*memory=&mem;Scanner scan;Scanner*dirty_scanner=&scan;StreamBuffer staging_buffer{instance,scheduler,MemoryUsage::Upload,1024};
 vk::Buffer UploadCopies(Buffer&,std::span<vk::BufferCopy>,size_t);
};
static std::unordered_map<const BufferCache*,std::unique_ptr<StreamBuffer>>cached_upload_pools1690;
"""
methods='\n'.join(function(b,'StreamBuffer::'+n) for n in ['Map','Commit()','CommitSnapshot','SealSnapshots','CommitTick','ReserveWatches','WaitPendingOperations','Seal115','Rotate115'])
methods+='\n'+function(u,'BufferCache::UploadCopies')
tests=r"""
} // namespace
using namespace VideoCore;
int main(){
 const char* flag="/tmp/me1-build/t1690/test.flag";
 {FILE*f=fopen(flag,"wb");fputs("0",f);fclose(f);} CachedUpload1690::Freeze(flag);assert(!CachedUpload1690::enabled);
 {FILE*f=fopen(flag,"wb");fputs("1",f);fclose(f);} CachedUpload1690::Freeze(flag);assert(!CachedUpload1690::enabled);assert(CachedUpload1690::Read(flag));
 BufferCache c;Buffer dst(c.instance,c.scheduler,MemoryUsage::DeviceLocal,0,0,32*1024*1024);
 // OFF keeps reference pool and coherent write-only behavior.
 coherent=true;c.staging_buffer.is_coherent=true;std::vector<vk::BufferCopy> cp{{0,0,65}};
 auto h=c.UploadCopies(dst,cp,65);assert(h==c.staging_buffer.Handle());assert(cached_upload_pools1690.empty());assert(flushes==0);assert((events==std::vector<std::string>{"copy","hash"}));
 CachedUpload1690::enabled=true;coherent=false;events.clear();cp={{0,0,65}};
 h=c.UploadCopies(dst,cp,65);assert(h!=c.staging_buffer.Handle());assert((events==std::vector<std::string>{"copy","hash","flush"}));auto&pool=*cached_upload_pools1690[&c];assert(pool.offset==128);
 cp={{0,0,65}};h=c.UploadCopies(dst,cp,65);assert(cp[0].srcOffset==128);assert(pool.offset==256);
 // A different preparation pins its generation; wrapping rotates without reuse.
 Candidate115::preparing=true;events.clear();auto [p,off]=pool.Map(CachedUpload1690::RingBytes-256);assert(p);pool.Commit();assert(pool.current_watches[pool.current_watch_cursor-1].tick==UINT64_MAX);
 auto old=pool.Handle();auto [q,o]=pool.Map(65);assert(q && o==0 && pool.Handle()!=old);assert(!Candidate115::retired.empty());pool.Commit();
 pool.Seal115(4);Candidate115::preparing=false;
 // Independent ordinary ring wrap waits for outstanding GPU consumers.
 StreamBuffer small(c.instance,c.scheduler,MemoryUsage::CachedUpload1690,128);auto [a,x]=small.Map(65);assert(a);small.Commit();c.scheduler.tick=2;auto [d,y]=small.Map(1);assert(d && y==0);assert(!c.scheduler.waits.empty());small.Commit();
 // Ring overcapacity uses the temporary path; flush precedes retirement and return.
 events.clear();cp={{0,0,CachedUpload1690::RingBytes+1}};auto nr=Candidate115::retired.size();c.UploadCopies(dst,cp,cp[0].size);assert((events==std::vector<std::string>{"copy","hash","flush"}));assert(Candidate115::retired.size()==nr+1);
 // No scanner: ON leaves the original Upload route selected.
 c.dirty_scanner=nullptr;events.clear();cp={{0,0,4}};assert(c.UploadCopies(dst,cp,4)==c.staging_buffer.Handle());assert((events==std::vector<std::string>{"copy"}));
 puts("PASS: OFF freeze, ring hash/flush, atom alignment, generation pin/rotation, wrap wait, temporary flush/retirement, scanner exclusion");
}
"""
(T/'bank.cpp').write_text(preamble+methods+tests)
cmd=['g++','-std=c++23','-O1','-g','-fsanitize=address,undefined','-I'+str(R/'source'),str(T/'bank.cpp'),'-o',str(T/'bank')]
p=subprocess.run(cmd,capture_output=True,text=True);(O/'bank-build.log').write_text(p.stdout+p.stderr)
if p.returncode:print(p.stderr[-5000:]);raise SystemExit(p.returncode)
p=subprocess.run([str(T/'bank')],capture_output=True,text=True);(O/'bank.log').write_text(p.stdout+p.stderr);print(p.stdout+p.stderr);assert p.returncode==0
(O/'bank-result.json').write_text(json.dumps({'status':'PASS','literal_functions':['UploadCopies','Map','CommitTick','WaitPendingOperations','Seal115','Rotate115'],'limits':'VMA allocation, GPU scheduler and dirty scanner internals mocked. No Horizon/cache hardware performance claim. Actual call ordering and ring watch logic executed.','sanitizers':'ASan UBSan'},indent=2))
