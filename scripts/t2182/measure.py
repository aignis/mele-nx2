"""Measure real Boost buckets/page table with the existing literal registration fixture."""
import pathlib,subprocess,json,hashlib,sys
O=pathlib.Path('/mnt/v/masseffect/me1-sw2/out/t2182-bucket-memory');O.mkdir(exist_ok=True)
repo='/mnt/v/masseffect/me1-sw2';commits={'ids':'1b30f57886b8226759d5ae712bc3791791cae5d8','bucket':'7b41b14e0767d0cb3dc7c9b8eab44c41642ceab2'}
git=lambda c,p:subprocess.check_output(['git','-C',repo,'show',c+':'+p]).decode()
base='renderer/base133/base/'
# Use literal SlotId definition, avoiding unrelated SlotVector/logging dependencies.
s=git(commits['ids'],base+'common/slot_vector.h');slot=s[s.index('struct SlotId {'):s.index('\ntemplate <class T>')]
incs=json.loads(pathlib.Path('/mnt/v/masseffect/me1-sw2/out/t2174-id-buckets/recipe.json').read_text())['units'][0]['command']
boost=['-I/home/icasula/e3-t5-f952-20261123/upstream/externals/ext-boost']+[x for x in incs if x.startswith('-I') and 'ext-boost/' in x]
# Commands store some include options as separate tokens.
for i,x in enumerate(incs[:-1]):
 if x=='-I' and 'ext-boost/' in incs[i+1]:boost+=['-I'+incs[i+1]]
common=r'''
#include <array>
#include <limits>
#include <compare>
#include <cstdlib>
#include <new>
#include <boost/container/small_vector.hpp>
#include "common/types.h"
namespace Common { SLOT }
using ImageId=Common::SlotId;
#include "video_core/multi_level_page_table.h"
using VideoCore::MultiLevelPageTable;
struct Meter {size_t live=0,peak=0,count=0,peak_count=0,total=0;};Meter meter;bool tracking=false;
struct alignas(std::max_align_t) Header {size_t size;bool counted;};
void* operator new(size_t n){auto* h=(Header*)std::malloc(sizeof(Header)+n);if(!h)throw std::bad_alloc();h->size=n;h->counted=tracking;if(tracking){meter.live+=n;meter.peak=std::max(meter.peak,meter.live);++meter.count;++meter.total;meter.peak_count=std::max(meter.peak_count,meter.count);}return h+1;}
void operator delete(void* p)noexcept{if(!p)return;auto* h=(Header*)p-1;if(h->counted){meter.live-=h->size;--meter.count;}std::free(h);}
void* operator new[](size_t n){return ::operator new(n);}void operator delete[](void* p)noexcept{::operator delete(p);}void operator delete(void* p,size_t)noexcept{::operator delete(p);}void operator delete[](void* p,size_t)noexcept{::operator delete(p);}
'''.replace('SLOT',slot)
main=r'''
struct Snapshot {const char* stage;Meter m;size_t entries,payload,capacity;};
int main(){constexpr u64 P=1<<20,H=(1ULL<<36)+3;std::array<Snapshot,6> snaps;size_t k=0;
std::vector<Image> prepared={{{H,2*P+17}},{{H+19,3}},{{H+4*P,11}}};
// Add a dense bucket to cross the real small_vector inline threshold (16).
for(int i=0;i<40;++i)prepared.push_back({{H+8*P+u64(i)*32,7}});
size_t callbacks=0;u64 checksum=0;tracking=true;
{
Cache c;c.slot_images.values=std::move(prepared);
auto snapshot=[&](const char* label){size_t entries=0,capacity=0;for(size_t p=0;p<(1<<20);++p)if(auto* e=c.page_table.find(p)){entries+=e->size();capacity+=e->capacity();}snaps[k++]={label,meter,entries,entries*sizeof(typename Cache::Traits::Entry::value_type),capacity*sizeof(typename Cache::Traits::Entry::value_type)};};
snapshot("constructed");
for(u32 i=0;i<c.slot_images.values.size();++i)c.RegisterImage(ImageId{i});snapshot("registered");
for(int repeat=0;repeat<32;++repeat)for(auto [a,n]:std::array<std::pair<u64,u64>,5>{{{H,3*P},{H+4*P,20},{H+4*P+1,1},{H+19,2},{H+8*P,2*P}}})c.ForEachImageInRegion(a,n,[&](ImageId id,Image&){++callbacks;checksum=checksum*31+id.index;});
snapshot("queried");
c.UnregisterImage(ImageId{0});c.slot_images.values[0].info={H+4*P+2,7};c.RegisterImage(ImageId{0});snapshot("reused_id");
for(u32 i=0;i<c.slot_images.values.size();++i)c.UnregisterImage(ImageId{i});snapshot("unregistered");
}
tracking=false;snaps[k++]={"destroyed",meter,0,0,0};
std::cout<<"{\"sizeof_id\":"<<sizeof(ImageId)<<",\"sizeof_element\":"<<sizeof(typename Cache::Traits::Entry::value_type)<<",\"sizeof_bucket\":"<<sizeof(Cache::Traits::Entry)<<",\"sizeof_table\":"<<sizeof(Cache::PageTable)<<",\"callbacks\":"<<callbacks<<",\"checksum\":"<<checksum<<",\"snapshots\":[";
for(size_t i=0;i<k;++i){auto& s=snaps[i];if(i)std::cout<<',';std::cout<<"{\"stage\":\""<<s.stage<<"\",\"live_requested_bytes\":"<<s.m.live<<",\"peak_requested_bytes\":"<<s.m.peak<<",\"live_allocations\":"<<s.m.count<<",\"peak_allocations\":"<<s.m.peak_count<<",\"total_allocations\":"<<s.m.total<<",\"entries\":"<<s.entries<<",\"payload_bytes\":"<<s.payload<<",\"capacity_payload_bytes\":"<<s.capacity<<'}';}std::cout<<"]}\n";
}
'''
results={}
for name,c in commits.items():
 R=O/name;R.mkdir(exist_ok=True)
 for p in ['common/types.h','common/object_pool.h','video_core/multi_level_page_table.h']:
  dest=R/p;dest.parent.mkdir(exist_ok=True,parents=True);dest.write_text(git(c,base+p))
 fixture=pathlib.Path('/mnt/v/masseffect/me1-sw2/out/'+('t2174-id-buckets' if name=='ids' else 't2154-bucket-entry')+'/registration-switch/bank.cpp').read_text().split('int main(){')[0]
 fixture=fixture.replace('using u64=uint64_t;using u32=uint32_t;using VAddr=u64;using PAddr=u64;using ImageId=int;','')
 fixture=fixture.replace('namespace boost::container {template<class T,size_t N>using small_vector=std::vector<T>;}','')
 start=fixture.index('template<class T>struct MultiLevelPageTable');end=fixture.index('struct Cache',start);fixture=fixture[:start]+fixture[end:]
 fixture=fixture.replace('operator[](int i)','operator[](ImageId i)').replace('values.at(i)','values.at(i.index)').replace('Insert(int id,u64){return id;}','Insert(ImageId id,u64){return id.index;}')
 cpp=R/'bank.cpp';cpp.write_text('#include <algorithm>\n'+common+fixture+main)
 command=['g++','-std=c++23','-O2','-I'+str(R),*boost,str(cpp),'-o',str(R/'bank')]
 command[1:1]=['-MMD','-MF',str(R/'bank.d')]
 subprocess.run(command,check=True)
 deps=(R/'bank.d').read_text().replace('\\\n',' ').split(':',1)[1].split()
 (R/'dependencies.json').write_text(json.dumps({p:hashlib.sha256(pathlib.Path(p).read_bytes()).hexdigest() for p in deps},indent=2))
 out=subprocess.check_output([str(R/'bank')],text=True);results[name]=json.loads(out);(R/'result.json').write_text(out);(R/'command.json').write_text(json.dumps(command,indent=2))
assert all(a['entries']==b['entries'] for a,b in zip(results['ids']['snapshots'],results['bucket']['snapshots']))
assert results['ids']['callbacks']==results['bucket']['callbacks'] and results['ids']['checksum']==results['bucket']['checksum']
(O/'toolchain.txt').write_text(subprocess.check_output(['g++','--version'],text=True))
(O/'comparison.json').write_text(json.dumps(dict(commits=commits,results=results,limits=['Linux x86_64 requested allocation bytes, not RSS or allocator usable bytes.','Real upstream ObjectPool reserves 8192 L1 arrays even when mostly unconstructed; reservation is counted, not physical residency.','No Switch allocation measurement; ABI/allocator/Boost differences must be checked there.','Fixture has 43 images including 40-entry dense bucket; synthetic, not a game memory estimate.','Prior T2174 equivalence reused; no ASan or Switch rebuild.','After destruction the dense-bucket spill allocation remains live in both variants: actual ObjectPool Storage destructor does not destroy its contained L1 array; no production fix included.']),indent=2))
print(json.dumps(results,indent=2))
