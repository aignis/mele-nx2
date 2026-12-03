"""Compile literal bucket registration and traversal against counted slot access.

Usage: bank.py SOURCE_ROOT OUTPUT_DIR [--expect-old-filter]
The optional negative control proves that the pre-BucketEntry implementation
does read rejected images. It must not be used to approve the production cut.
"""
import hashlib, json, pathlib, subprocess, sys
R=pathlib.Path(sys.argv[1]); O=pathlib.Path(sys.argv[2]); O.mkdir(parents=True,exist_ok=True)
negative='--expect-old-filter' in sys.argv
h=(R/'renderer/base133/base/video_core/texture_cache/texture_cache.h').read_text(encoding='utf-8-sig')
c=(R/'renderer/base133/layers/01/texture_cache.cpp').read_text(encoding='utf-8-sig')
a=h.index('    using ImageIds ='); b=h.index('    using PageTable =',a); b=h.index(';',b)+1
types=h[a:b]
a=h.index('    template <',h.index('void RunGarbageCollector();')); b=h.index('    /// Copies image memory',a)
walk=h[a:b].replace('private:','public:')
registration=''
for name in ['RegisterImage','UnregisterImage']:
    marker='void TextureCache::'+name+'('
    a=c.index(marker)
    if '--linux' in sys.argv: a=c.index(marker,a+len(marker))
    b=c.index('\n}',a)+2
    registration+=c[a:b].replace('TextureCache::','')+'\n'
common=r'''
#include <algorithm>
#include <cassert>
#include <cstdint>
#include <iostream>
#include <map>
#include <type_traits>
#include <vector>
using u64=uint64_t;using u32=uint32_t;using VAddr=u64;using PAddr=u64;using ImageId=int;
namespace boost::container {template<class T,size_t N>using small_vector=std::vector<T>;}
namespace ImageFlagBits {constexpr unsigned Registered=1,Picked=128;}
namespace T31 {int registered=0;} namespace T32 {u64 image_bytes=0;}
namespace Common {u64 AlignUp(u64 n,u64 a){return (n+a-1)&~(a-1);}}
bool True(unsigned n){return n!=0;}bool False(unsigned n){return n==0;}
#define ASSERT_MSG(cond,...) assert(cond)
#define UNREACHABLE_MSG(...) assert(false)
struct Image {struct Info {u64 guest_address,guest_size;}info;unsigned flags=0;size_t lru_id=0;ImageId cache_id=0;bool Overlaps(u64 a,size_t n){return a<info.guest_address+info.guest_size&&info.guest_address<a+n;}};
struct Slots {std::vector<Image> values;int reads=0;Image& operator[](int i){++reads;return values.at(i);}};
struct Lru {size_t Insert(int id,u64){return id;}void Free(size_t){}};
template<class T>struct MultiLevelPageTable {using E=typename T::Entry;std::map<u64,E> pages;E& operator[](u64 p){return pages[p];}E* find(u64 p){auto i=pages.find(p);return i==pages.end()?nullptr:&i->second;}};
'''
cpp=common+'struct Cache {\n'+types+'\nSlots slot_images;PageTable page_table;Lru lru_cache;u64 total_used_memory=0,gc_tick=0;static constexpr unsigned PageShift=20;\n'+walk+registration+'};\n'
cpp+=r'''
int main(){Cache c;constexpr u64 P=1<<20;constexpr u64 H=(1ULL<<36)+3;
// Non-aligned full 64-bit addresses and sizes must survive bucket storage.
c.slot_images.values={{{H,2*P+17}},{{H+19,3}},{{H+4*P,11}}};
for(int i=0;i<3;++i)c.RegisterImage(i);
assert(T31::registered==3);
std::vector<int> seen;
c.ForEachImageInRegion(H,3*P,[&](int id,Image&){seen.push_back(id);});
assert((seen==std::vector<int>{0,1}));
c.slot_images.reads=0;
c.ForEachImageInRegion(H,3*P,[&](int,Image&){});
int duplicate_reads=c.slot_images.reads-2;
c.UnregisterImage(0);c.slot_images.values[0].info={H+4*P+2,7};c.RegisterImage(0);
seen.clear();c.ForEachImageInRegion(H,3*P,[&](int id,Image&){seen.push_back(id);});
assert((seen==std::vector<int>{1}));
seen.clear();c.ForEachImageInRegion(H+4*P,20,[&](int id,Image&){seen.push_back(id);});
assert((seen==std::vector<int>{2,0}));
// Exact-match filtering must happen before slot access, including overlapping peers.
c.slot_images.reads=0;seen.clear();
c.ForEachImageInRegion<true>(H+4*P+1,1,[&](int id,Image&){seen.push_back(id);});
assert(seen.empty());int rejected_reads=c.slot_images.reads;
// Region misses in an occupied bucket also need zero image accesses.
c.slot_images.reads=0;c.ForEachImageInRegion(H+4*P+100,1,[&](int,Image&){assert(false);});
rejected_reads+=c.slot_images.reads+duplicate_reads;
// Repeated buckets for a multi-page entry must be rejected before the slot lookup.
c.slot_images.reads=0;seen.clear();
c.ForEachImageInRegion(H+19,2,[&](int id,Image&){seen.push_back(id);});assert((seen==std::vector<int>{1}));
for(int i=0;i<3;++i)c.UnregisterImage(i);
assert(T31::registered==0&&T32::image_bytes==0&&c.total_used_memory==0);
for(auto& [p,entries]:c.page_table.pages)assert(entries.empty());
// Size must also retain bits above 32: exercise a tail beyond 4 GiB.
c.slot_images.values[0].info={H,(1ULL<<32)+P+31};c.RegisterImage(0);
seen.clear();c.ForEachImageInRegion(H+(1ULL<<32)+P+30,1,[&](int id,Image&){seen.push_back(id);});
assert((seen==std::vector<int>{0}));c.UnregisterImage(0);
for(auto& [p,entries]:c.page_table.pages)assert(entries.empty());
std::cout<<"registration/unregistration/ID reuse/order/full address PASS; rejected_reads="<<rejected_reads<<'\n';
return rejected_reads?17:0;
}
'''
(O/'bank.cpp').write_text(cpp)
subprocess.run(['g++','-std=c++23','-O1','-g','-fsanitize=address,undefined','-fno-omit-frame-pointer',str(O/'bank.cpp'),'-o',str(O/'bank')],check=True)
p=subprocess.run([str(O/'bank')],capture_output=True,text=True)
(O/'run.log').write_text(p.stdout+p.stderr)
assert p.returncode==(17 if negative else 0),p.stdout+p.stderr
result=dict(status='EXPECTED_OLD_FILTER_FAILURE' if negative else 'PASS',source_header_sha256=hashlib.sha256(h.encode()).hexdigest(),literal_registration_and_iterator=True,sanitizers=['ASan','UBSan'],returncode=p.returncode,output=p.stdout)
(O/'bank.json').write_text(json.dumps(result,indent=2));print(json.dumps(result))
