"""Exercise production binding storage/update snippets, with a labelled descriptor test double.
No Vulkan rendering or physical performance claim. Run in WSL with repository path argument.
"""
from pathlib import Path
import subprocess,sys,json
r=Path(sys.argv[1]);o=Path('/mnt/v/masseffect/me1-sw2/out/t2842');w=Path('/tmp/me1-build/t2842-test');w.mkdir(parents=True,exist_ok=True);o.mkdir(parents=True,exist_ok=True)
s=(r/'renderer/base133/layers/01/vk_rasterizer.cpp').read_text();h=(r/'renderer/base133/base/video_core/renderer_vulkan/vk_rasterizer.h').read_text()
struct=h.split('    struct ImageBinding {')[1].split('    bool fault_process_pending')[0]
struct='    struct ImageBinding {'+struct
null=s.split('            ASSERT(num_images < image_bindings.size());')[1].split('            image_descriptor_array_sizes.push_back(1);')[0]
valid=s.split('            auto& [image_id, desc] = image_bindings[num_images++];')[1].split('            if (mip_fallback_mode')[0]
code=r'''
#include <array>
#include <cassert>
#include <memory>
#include <vector>
#include <utility>
#include <cstdio>
namespace VideoCore {
using ImageId=unsigned;
struct TextureCache {
 enum class BindingType {Texture,Storage};
 struct ImageDesc { unsigned payload=0;BindingType type{BindingType::Texture};ImageDesc()=default;ImageDesc(unsigned id,bool write):payload(id),type(write?BindingType::Storage:BindingType::Texture){} };
}; }
namespace Shader { constexpr unsigned NUM_IMAGES=64; }
struct Bank {
'''+struct+r'''
 unsigned num_images=0;
 void empty() { assert(num_images<image_bindings.size());
'''+null+r'''
 }
 void put(unsigned tsharp,bool image_desc) {assert(num_images<image_bindings.size());auto& [image_id,desc]=image_bindings[num_images++];
'''+valid+r'''
 image_id=tsharp; }
};
int main(){Bank b; unsigned checksum=0;
 for(unsigned round=0;round<1000;round++){
  b.num_images=0;std::vector<std::pair<VideoCore::ImageId,VideoCore::TextureCache::ImageDesc>> old;
  unsigned n=round%64+1;
  for(unsigned i=0;i<n;i++){
   if((round+i)%3==0){b.empty();old.emplace_back();}
   else {bool storage=(round+i)%2; b.put(i+1,storage);old.emplace_back(i+1,VideoCore::TextureCache::ImageDesc(i+1,storage));}
  }
  assert(b.num_images==old.size());
  for(unsigned i=0;i<n;i++){auto& x=b.image_bindings[i];assert(x.image_id==old[i].first);assert(x.desc.type==old[i].second.type);if(x.image_id)assert(x.desc.payload==old[i].second.payload);checksum+=x.image_id;}
 }
 b.num_images=0;b.put(1,true);b.num_images=0;b.empty();assert(b.image_bindings[0].desc.type==VideoCore::TextureCache::BindingType::Texture);
 printf("PASS 1000 reuse cycles, null-after-storage, variable counts/capacity64 checksum=%u\n",checksum);
}
'''
(w/'bindings.cpp').write_text(code)
cmd=['clang++-19','-std=c++23','-O1','-g','-fsanitize=address,undefined',str(w/'bindings.cpp'),'-o',str(w/'bindings')]
subprocess.run(cmd,check=True);p=subprocess.run([str(w/'bindings')],capture_output=True,text=True,check=True);(o/'quick-test.log').write_text(p.stdout+p.stderr);print(p.stdout);(o/'quick-test-command.json').write_text(json.dumps(cmd,indent=2)+'\n')

# Freestanding C++ adapter avoids requiring a Linux cross-libstdc++ install.
# Storage/construct snippets are identical; only container fixture changes.
armcode=code
for inc in ['array','cassert','memory','vector','utility','cstdio']:
 armcode=armcode.replace('#include <'+inc+'>','')
fixture=r"""
extern "C" int printf(const char*,...);
extern "C" void abort();
#define assert(x) ((x)?(void)0:abort())
using size_t=__SIZE_TYPE__;
void* operator new(size_t,void* p){return p;}
namespace std {
using ::printf;
template<class A,class B> struct pair { A first{};B second{};pair()=default;pair(A a,B b):first(a),second(b){} };
template<class T,size_t N> struct array {T v[N];T& operator[](size_t i){return v[i];}constexpr size_t size()const{return N;} };
template<class T> struct vector {T v[64];size_t n=0;void emplace_back(){v[n++]=T{};}template<class A,class B>void emplace_back(A a,B b){v[n++]=T(a,b);}size_t size()const{return n;}T& operator[](size_t i){return v[i];}};
template<class T,class A,class B>void construct_at(T* p,A a,B b){new(p)T(a,b);}
}
"""
(w/'bindings-arm64.cpp').write_text(fixture+armcode)
arm=['clang++-19','--target=aarch64-linux-gnu','-std=c++23','-O2','-fno-exceptions','-fno-rtti','-nostdinc++','-c',str(w/'bindings-arm64.cpp'),'-o',str(w/'bindings-arm64.o')]
subprocess.run(arm,check=True)
subprocess.run(['aarch64-linux-gnu-gcc','-static',str(w/'bindings-arm64.o'),'-o',str(w/'bindings-arm64')],check=True)
p=subprocess.run(['qemu-aarch64-static',str(w/'bindings-arm64')],capture_output=True,text=True,check=True)
(o/'qemu-test.log').write_text(p.stdout+p.stderr);print('QEMU ARM64',p.stdout)
