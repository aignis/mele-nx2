"""Extract both production UploadCopies bodies; stub allocation/timeline, not copying."""
from pathlib import Path
import subprocess,sys,json,hashlib
R=Path(sys.argv[1]);commit=sys.argv[2];W=Path('/tmp/me1-build/t2557');W.mkdir(parents=True,exist_ok=True)
O=Path('/mnt/v/masseffect/me1-sw2/out/t2557');O.mkdir(parents=True,exist_ok=True)
paths=['renderer/base133/layers/01/'+n for n in ['buffer_cache.cpp','t2557_upload_hooks.h','t2552_consume_hooks.h']];sources=[]
for path in paths:
 b=subprocess.check_output(['git','--git-dir=/mnt/v/masseffect/me1-sw2/.git','show',commit+':'+path]);p=W/Path(path).name;p.write_bytes(b);assert p.read_bytes()==b;sources.append(dict(path=path,sha256=hashlib.sha256(b).hexdigest(),blob_equal=True))
s=(W/'buffer_cache.cpp').read_text();signature='vk::Buffer BufferCache::UploadCopies('
def body(start):
 a=s.index(signature,start);j=s.index('{',a);depth=1;k=j+1
 while depth:depth+=(s[k]=='{')-(s[k]=='}');k+=1
 return s[a:k],k
first,end=body(0);second,end=body(end)
prefix=r'''
#include "t2557_upload_hooks.h"
#include <cassert>
#include <vector>
#include <memory>
#include <span>
#include <cstring>
#include <functional>
#include <cstdio>
using u8=unsigned char;using VAddr=uint64_t;
#define VK_NULL_HANDLE 0
namespace vk {using Buffer=uintptr_t;struct BufferCopy{size_t srcOffset,dstOffset,size;};namespace BufferUsageFlagBits{constexpr int eTransferSrc=1;}}
enum class MemoryUsage{Upload};
struct Scheduler{std::vector<std::function<void()>> retired;int CurrentTick(){return 1;}};
namespace Candidate115{template<class F>void Retire(Scheduler&s,F f){auto owned=std::make_shared<F>(std::move(f));s.retired.push_back([owned]{(*owned)();});}}
namespace T31{int staging_peak,fallback;void Peak(int&,size_t){}}
namespace T292{void Touch(void*,int){}}
struct Buffer{std::vector<u8> mapped_data;VAddr addr=0x1000;static inline int allocations=0,live=0;
 Buffer():mapped_data(128){} Buffer(int&,Scheduler&,MemoryUsage,int,int,size_t n):mapped_data(n){++allocations;++live;addr=0;}
 ~Buffer(){if(!addr)--live;}VAddr CpuAddr(){return addr;}vk::Buffer Handle(){return reinterpret_cast<uintptr_t>(this);}};
struct Staging{bool fallback=false;unsigned maps=0,commits=0;std::vector<u8> data=std::vector<u8>(128);std::pair<u8*,size_t> Map(size_t){++maps;return {fallback?nullptr:data.data(),16};}void Commit(){++commits;}vk::Buffer Handle(){return 123;}};
struct Memory{std::vector<u8> guest=std::vector<u8>(128);unsigned copies=0;bool mutate=false;
 void CopySparseMemory(VAddr a,void*out,size_t n){++copies;memcpy(out,guest.data()+a-0x1000,n);if(mutate)memset(guest.data()+a-0x1000,0xbb,n);}};
struct Dirty{std::function<void(VAddr,size_t)> after_copy_sparse_hook;unsigned seen=0;void OnUploadStaged(VAddr,const void*,size_t){++seen;}};
struct BufferCache{int instance=0;Scheduler scheduler;Staging staging_buffer;Memory mem;Memory*memory=&mem;Dirty dirty;Dirty*dirty_scanner=&dirty;vk::Buffer UploadCopies(Buffer&,std::span<vk::BufferCopy>,size_t);};
struct Read{uint64_t va;std::vector<u8> bytes;};std::vector<Read> reads;bool enabled=false;
extern "C" int lift_r0_enabled(){return enabled;}
extern "C" void lift_r0_event(uint32_t kind,const void* source,uint64_t ticket,const void*key,const uint32_t*p,size_t n,uint64_t va,uint32_t route){
 assert(kind==R0_READ_VERSION && !source && !ticket && key && route==3);const auto*b=reinterpret_cast<const u8*>(p);reads.push_back({va,{b,b+n}});
}
'''
suffix=r'''
int main(){for(bool on:{false,true})for(bool fallback:{false,true}){
 enabled=on;reads.clear();Buffer::allocations=0;BufferCache cache;Buffer buffer;cache.staging_buffer.fallback=fallback;cache.mem.mutate=true;
 // A mutation happens inside the copy, before observer: observing guest would get B.
 std::fill(cache.mem.guest.begin(),cache.mem.guest.end(),0xaa);
 cache.dirty.after_copy_sparse_hook=[&](VAddr a,size_t n){memset(cache.mem.guest.data()+a-0x1000,0xcc,n);};
 auto upload=[&]{std::vector<vk::BufferCopy> copies{{1,3,7},{12,31,5}};auto handle=cache.UploadCopies(buffer,copies,24);assert(handle);if(!fallback){assert(copies[0].srcOffset==17 && copies[1].srcOffset==28);}else assert(copies[0].srcOffset==1);};
 upload();cache.dirty.after_copy_sparse_hook={};std::fill(cache.mem.guest.begin(),cache.mem.guest.end(),0xbb);upload();
 assert(cache.mem.copies==4 && cache.dirty.seen==4 && cache.staging_buffer.maps==2);
 assert(Buffer::allocations==(fallback?2:0));assert(cache.staging_buffer.commits==(fallback?0:2));
 assert(Buffer::live==(fallback?2:0));for(auto&f:cache.scheduler.retired)f();assert(!Buffer::live);
 if(on){assert(reads.size()==4);for(size_t i=0;i<4;i++){assert(reads[i].va==(i%2?0x101f:0x1003));assert(reads[i].bytes==std::vector<u8>(i%2?5:7,i<2?0xaa:0xbb));}}
 else assert(reads.empty());
 std::span<vk::BufferCopy> empty;assert(!cache.UploadCopies(buffer,empty,0));assert(cache.mem.copies==4 && cache.staging_buffer.maps==2);
 }puts("PASS production UploadCopies ring/temp A->B; unaligned odd byte ranges; guest reuse after copy; OFF identical copy/allocation/commit counts; existing retirement");}
'''
rows=[]
for branch,method in [('switch',first),('host',second)]:
 cpp=prefix+method+suffix;(O/f'{branch}-bank.cpp').write_text(cpp);src=W/f'{branch}.cpp';src.write_text(cpp)
 for san,flags in [('plain',[]),('asan-ubsan',['-fsanitize=address,undefined']),('tsan',['-fsanitize=thread'])]:
  exe=W/f'{branch}-{san}'
  for phase,cmd in [('compile',['clang++-19','-std=c++23','-O1','-g','-pthread','-DT8_DIRTY_SCANNER_TEST','-I'+str(W),*flags,str(src),'-o',str(exe)]),('run',[str(exe)])]:
   p=subprocess.run(cmd,capture_output=True,text=True,timeout=90);(O/f'{branch}-{san}-{phase}.log').write_text(p.stdout+p.stderr);print(branch,san,phase,p.returncode,(p.stdout+p.stderr)[-1000:],flush=True);rows.append(dict(branch=branch,sanitizer=san,phase=phase,returncode=p.returncode));assert not p.returncode
(O/'result.json').write_text(json.dumps(dict(source_commit=commit,sources=sources,status='PASS',tests=rows,limits=['Production function bodies; controlled allocator, dirty scanner, timeline and sparse-memory implementation','No atomic guest snapshot, direct imports, cached hits, image copies or GPU writes/completion covered','Route 3 byte count extension; source NULL inherits active CP binding, otherwise partial']),indent=2))
