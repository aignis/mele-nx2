from pathlib import Path
import subprocess
R=Path(__file__).resolve().parent
O=Path('/mnt/v/masseffect/me1-sw2/out/cached-upload-on133');T=Path('/tmp/me1-build/t1698')
s=(R/'source/buffer.cpp').read_text()
a=s.index('    const auto attempt =');b=s.index('\n    const auto wait =',a);attempt=s[a:b]
header=r"""
#include <cassert>
#include <cstdint>
#include <vector>
#include "cached_upload1690.h"
using VkResult=int;
constexpr int VK_SUCCESS=0;
constexpr int VK_MEMORY_PROPERTY_HOST_VISIBLE_BIT=1,VK_MEMORY_PROPERTY_HOST_COHERENT_BIT=2,VK_MEMORY_PROPERTY_HOST_CACHED_BIT=4;
constexpr int VMA_ALLOCATION_CREATE_WITHIN_BUDGET_BIT=8,VMA_ALLOCATION_CREATE_MAPPED_BIT=16,VMA_ALLOCATION_CREATE_HOST_ACCESS_SEQUENTIAL_WRITE_BIT=32,VMA_ALLOCATION_CREATE_HOST_ACCESS_RANDOM_BIT=64;
using VkMemoryPropertyFlags=int;using VmaAllocationCreateFlags=int;using VkMemoryPropertyFlagBits=int;
enum VmaMemoryUsage{VMA_MEMORY_USAGE_AUTO_PREFER_DEVICE,VMA_MEMORY_USAGE_AUTO_PREFER_HOST};
namespace VideoCore {enum class MemoryUsage{DeviceLocal,Upload,Download,Stream,CachedUpload1690};}
using VideoCore::MemoryUsage;
struct Info{int flags,usage,requiredFlags,preferredFlags;};
std::vector<Info> seen;int fails=0;
namespace M2 {int CreateBuffer(int,int*,Info* i,int*,int*,int*){seen.push_back(*i);if(fails){--fails;return -2;}return 0;}}
void t196_vma_begin(int){}void t196_vma_end(int){}
"""
def fun(name):
 a=s.index(name);a=s.rfind('\n',0,a)+1;b=s.index('{',a);i=b+1;d=1
 while d:d+=(s[i]=='{')-(s[i]=='}');i+=1
 return s[a:i]
helpers='\n'.join(fun(n) for n in ['MemoryUsagePreferredVmaFlags','MemoryUsageVmaFlags','MemoryUsageVma('])
# Preserve actual lambda body; only the Vulkan boundary is mocked.
main=r"""
int main(){
 int allocator=1,buffer_ci_unsafe=1,unsafe_buffer=0,allocation=0,out_value=0;int*out_alloc_info=&out_value;
 // lambda uses the real struct member .size
"""
attempt=attempt.replace('buffer_ci_unsafe.size','1')
main+=r"""
 Info alloc_ci{VMA_ALLOCATION_CREATE_WITHIN_BUDGET_BIT|MemoryUsageVmaFlags(MemoryUsage::CachedUpload1690),MemoryUsageVma(MemoryUsage::CachedUpload1690),VK_MEMORY_PROPERTY_HOST_VISIBLE_BIT|VK_MEMORY_PROPERTY_HOST_CACHED_BIT,MemoryUsagePreferredVmaFlags(MemoryUsage::CachedUpload1690)};
 bool cached_attempt=true;
"""+attempt+r"""
 assert(attempt()==0);assert(seen.size()==1);assert(seen[0].requiredFlags==5);assert((seen[0].flags&64)!=0);assert(cached_attempt);
 seen.clear();fails=1;assert(attempt()==0);assert(seen.size()==2);assert(seen[0].requiredFlags==5);assert(seen[1].requiredFlags==0);assert((seen[1].flags&32)!=0);assert(seen[1].preferredFlags==2);assert(!cached_attempt);
 assert(MemoryUsagePreferredVmaFlags(MemoryUsage::Download)==2);assert(MemoryUsageVmaFlags(MemoryUsage::Stream)==(16|32));assert(MemoryUsageVmaFlags(MemoryUsage::Upload)==(16|32));
 puts("PASS: cached required flags/random access, failed cached allocation falls back to original policy, Download/Stream/Upload policy preserved");
}
"""
(T/'allocation-bank.cpp').write_text(header+helpers+main)
p=subprocess.run(['g++','-std=c++23','-I'+str(R/'source'),str(T/'allocation-bank.cpp'),'-o',str(T/'allocation-bank')],capture_output=True,text=True)
(O/'allocation-bank-build.log').write_text(p.stdout+p.stderr);assert p.returncode==0,p.stderr
p=subprocess.run([str(T/'allocation-bank')],capture_output=True,text=True);(O/'allocation-bank.log').write_text(p.stdout+p.stderr);assert p.returncode==0;print(p.stdout)
