"""Differential execution of literal baseline/candidate iterator and selector bodies."""
import pathlib,subprocess,sys,json,hashlib
R=pathlib.Path(sys.argv[1]);O=pathlib.Path(sys.argv[2]);O.mkdir(parents=True,exist_ok=True)
recipe={'source_repo':'/mnt/v/masseffect/me1-sw2','base_commit':'40f1c79a2aed4723d036f0b424be45424b7d49bd'}
hpath='renderer/base133/base/video_core/texture_cache/texture_cache.h';cpath='renderer/base133/layers/01/texture_cache.cpp'
newh=(R/hpath).read_text();newc=(R/cpath).read_text()
def old(p):return subprocess.check_output(['git','-C',recipe['source_repo'],'show',recipe['base_commit']+':'+p],text=True)
oldh=old(hpath);oldc=old(cpath)
def methods(h,c,name):
 a=h.index('    template <',h.index('void RunGarbageCollector();'));b=h.index('    /// Copies image memory',a)
 s=h[a:b].replace('private:','public:')
 a=c.index('ImageId TextureCache::FindImageFromRange(');b=c.index('\n}',a)+2
 return s+'\n'+c[a:b].replace('TextureCache::','').replace('LOG_WARNING(Render_Vulkan,','ignore(')
common=r'''
#include <cassert>
#include <algorithm>
#include <vector>
#include <map>
#include <type_traits>
#include <cstdint>
#include <random>
#include <iostream>
using u64=uint64_t;using VAddr=u64;using PAddr=u64;using s32=int;using ImageId=int;
using ImageIds=std::vector<ImageId>;
namespace ImageFlagBits {constexpr unsigned Picked=128;}
constexpr int T8_DIAG_COMPUTE=0,T8_COMPUTE_BASE_ADDR=1,T8_COMPUTE_RANGE_OVERLAP=2;
namespace T8::Diag {int mode;int Get(int){return mode;}}
struct Image {struct Info {u64 guest_address,guest_size;}info;unsigned flags=0;bool safe=true;bool Overlaps(u64 a,size_t n){return a<info.guest_address+info.guest_size && info.guest_address<a+n;}bool SafeToDownload(){return safe;}};
namespace boost::container {template<class T,size_t N>using small_vector=std::vector<T>;}
template<class T>struct MultiLevelPageTable {using E=typename T::Entry;std::map<u64,E> pages;int queries=0;E* find(u64 p){++queries;auto i=pages.find(p);return i==pages.end()?nullptr:&i->second;}};
struct Traits {static constexpr int PageBits=20;};
template<class... A>void ignore(A&&...){}
'''
cpp=common
for name,h,c in [('Reference',oldh,oldc),('Candidate',newh,newc)]:
 a=h.index('    using ImageIds =');b=h.index('    using PageTable =',a);b=h.index(';',b)+1
 cpp+='struct '+name+' {'+h[a:b]+'PageTable page_table;std::vector<Image> slot_images;'+methods(h,c,name)+'\n};\n'
cpp+=r'''
template<class C>void reg(C& c,int id){auto& im=c.slot_images[id];for(u64 p=im.info.guest_address>>20;p<=((im.info.guest_address+im.info.guest_size-1)>>20);++p){if constexpr(requires{typename C::BucketEntry;})c.page_table.pages[p].push_back({im.info.guest_address,im.info.guest_size,id});else c.page_table.pages[p].push_back(id);}}
template<class C>void unreg(C& c,int id){for(auto& [p,ids]:c.page_table.pages)std::erase_if(ids,[&](const auto& e){if constexpr(requires{e.id;})return e.id==id;else return e==id;});}
int main(){std::mt19937 rng(5240);size_t cases=0;
for(int trial=0;trial<800;++trial){Reference r;Candidate c;
 for(int id=0;id<24;++id){u64 a=(rng()%8)*(1<<20)+(rng()%3)*32;u64 n=1+(rng()%(3<<20));Image im{{a,n},unsigned(rng()%16),bool(rng()%2)};r.slot_images.push_back(im);c.slot_images.push_back(im);reg(r,id);reg(c,id);}
 // Replace a live ID after unregistering: no stale bucket entries or retained marks.
 for(int id=0;id<4;++id){unreg(r,id);unreg(c,id);r.slot_images[id].info={u64(id)*(1<<20),u64(1+id)*(1<<20)};c.slot_images[id]=r.slot_images[id];reg(r,id);reg(c,id);}
 for(int mode:{T8_COMPUTE_BASE_ADDR,T8_COMPUTE_RANGE_OVERLAP,99})for(bool valid:{false,true})for(int q=0;q<32;++q){
 u64 a=q<24?r.slot_images[q].info.guest_address:u64(q-24)*(1<<20)-1;size_t n=q<24?r.slot_images[q].info.guest_size:(4<<20);
 T8::Diag::mode=mode;r.page_table.queries=c.page_table.queries=0;
 auto x=r.FindImageFromRange(a,n,valid),y=c.FindImageFromRange(a,n,valid);assert(x==y);
 if(mode==T8_COMPUTE_BASE_ADDR)assert(c.page_table.queries==1);else assert(c.page_table.queries==r.page_table.queries);
 for(size_t id=0;id<r.slot_images.size();++id){assert(r.slot_images[id].flags==c.slot_images[id].flags);assert(!(c.slot_images[id].flags&ImageFlagBits::Picked));}++cases;
 }
 // Verify callback order and short-circuit cleanup of the shared generic iterator.
 std::vector<int> x,y;r.ForEachImageInRegion(0,12<<20,[&](int id,Image&){x.push_back(id);});c.ForEachImageInRegion(0,12<<20,[&](int id,Image&){y.push_back(id);});assert(x==y);
 y.clear();c.ForEachImageInRegion(0,12<<20,[&](int id,Image&){y.push_back(id);return y.size()==7;});assert(y==std::vector<int>(x.begin(),x.begin()+7));
 for(size_t id=0;id<c.slot_images.size();++id)assert(c.slot_images[id].flags==r.slot_images[id].flags);
}
// Explicit empty first page, candidate overlaps from a later page, same-address size order.
Reference r;Candidate c;
for(Image im:std::vector<Image>{{{(1<<20)-1,3<<20},0,true},{{(1<<20)-1,1},0,false},{{2<<20,2<<20},0,true},{{(1<<20)-1,2<<20},0,true}}){int id=r.slot_images.size();r.slot_images.push_back(im);c.slot_images.push_back(im);reg(r,id);reg(c,id);}
for(u64 a:{u64(0),u64((1<<20)-1),u64(1<<20),u64(2<<20),u64(8<<20)})for(size_t n:{size_t(1),size_t(2<<20),size_t(4<<20)})for(bool v:{false,true})for(int m:{T8_COMPUTE_BASE_ADDR,T8_COMPUTE_RANGE_OVERLAP}){T8::Diag::mode=m;c.page_table.queries=0;assert(r.FindImageFromRange(a,n,v)==c.FindImageFromRange(a,n,v));if(m==T8_COMPUTE_BASE_ADDR)assert(c.page_table.queries==1);for(auto& im:c.slot_images)assert(!(im.flags&128));++cases;}
// Picked is no longer traversal state: a stale bit must neither suppress nor be mutated.
Candidate marked;marked.slot_images.push_back({{123,10},128,true});reg(marked,0);int visited=0;
marked.ForEachImageInRegion<true>(123,10,[&](int,Image&){++visited;});assert(visited==1&&marked.slot_images[0].flags==128);
// Exact-address callback order must match the filtered full-page order.
for(auto& im:c.slot_images)im.flags=0;
std::vector<int> rx,cx;auto addr=u64((1<<20)-1);
r.ForEachImageInRegion(addr,4<<20,[&](int id,Image& im){if(im.info.guest_address==addr)rx.push_back(id);});
c.ForEachImageInRegion<true>(addr,4<<20,[&](int id,Image&){cx.push_back(id);});assert(rx==cx);
// A multi-page image is visited exactly once, at its first intersecting bucket. Bucket ID
// order therefore remains observable while no per-image traversal mark is required.
Candidate stateless;
for(Image im:std::vector<Image>{{{0,3<<20},0,true},{{64,32},0,true},
                                      {{1<<20,2<<20},0,true},{{2<<20,64},0,true}}){
 int id=stateless.slot_images.size();stateless.slot_images.push_back(im);reg(stateless,id);
}
std::vector<int> all,tail;
stateless.ForEachImageInRegion(0,3<<20,[&](int id,Image&){all.push_back(id);});
stateless.ForEachImageInRegion(1<<20,2<<20,[&](int id,Image&){tail.push_back(id);});
assert((all==std::vector<int>{0,1,2,3}));assert((tail==std::vector<int>{0,2,3}));
// Nested walks are independent. The inner walk sees the current outer image too, and must
// not clear or otherwise disturb the outer walk's unique-visit state.
std::vector<int> outer,inner;
stateless.ForEachImageInRegion(0,3<<20,[&](int id,Image&){
 outer.push_back(id);
 if(id==0)stateless.ForEachImageInRegion(0,3<<20,[&](int nested,Image&){inner.push_back(nested);});
});
assert(all==outer);assert(all==inner);
// Early exit remains local to either walk and preserves the same bucket order.
std::vector<int> stopped;
stateless.ForEachImageInRegion(0,3<<20,[&](int id,Image&){stopped.push_back(id);return stopped.size()==2;});
assert((stopped==std::vector<int>{0,1}));
std::cout<<cases<<" differential queries PASS\n";
}
'''
(O/'bank.cpp').write_text(cpp)
subprocess.run(['g++','-std=c++23','-O1','-g','-fsanitize=address,undefined','-fno-omit-frame-pointer',str(O/'bank.cpp'),'-o',str(O/'bank')],check=True)
p=subprocess.run([str(O/'bank')],text=True,capture_output=True);(O/'run.log').write_text(p.stdout+p.stderr);assert p.returncode==0,p.stderr
result=dict(status='PASS',queries=int(p.stdout.split()[0]),seed=5240,sanitizers=['ASan','UBSan'],literal_iterator_and_selector=True,one_query_exact=True,consumer_policy='buffer_cache untouched',cases=['all modes / ensure_valid','order and size preference','empty page','page boundary','multipage unique visits','later page overlaps','unregister/reused IDs','bool early exit','stateless stale Picked','nested traversal independence','bucket ID order'],limits=['Fake images and page table; no GPU or physical validation'])
(O/'bank.json').write_text(json.dumps(result,indent=2));print(p.stdout)
