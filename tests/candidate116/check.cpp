// SPDX-License-Identifier: GPL-2.0-or-later
#include <vulkan/vulkan.hpp>
#include "capture116.h"
#include <cassert>
#include <thread>
#include <vector>
#include <chrono>
#include <cstdlib>
using namespace Blackbox116;
std::atomic<uint64_t> allocations{};
void* operator new(size_t n) {++allocations;if(auto p=std::malloc(n))return p;throw std::bad_alloc();}
void operator delete(void* p) noexcept {std::free(p);}
void operator delete(void* p,size_t) noexcept {std::free(p);}
int main(int argc,char** argv) {
 assert(argc>=2);Start(argv[1]);
 const vk::Buffer b{(VkBuffer)0x1000};const vk::Image im{(VkImage)0x2000};const vk::ImageView v{(VkImageView)0x3000};
 const vk::Pipeline pipeline{(VkPipeline)0x4000};
 Create(1,Id(b),4096);Address(Id(b),0x8000);Create(3,Id(im));Create(2,Id(v),4096,0x9000,Id(im),2,3);
 vk::DescriptorBufferInfo bi{b,24,512};vk::DescriptorImageInfo ii{{},v,vk::ImageLayout::eGeneral};
 std::array<vk::WriteDescriptorSet,2> writes{};
 writes[0].dstBinding=1;writes[0].descriptorCount=1;writes[0].descriptorType=vk::DescriptorType::eStorageBuffer;writes[0].pBufferInfo=&bi;
 writes[1].dstBinding=7;writes[1].descriptorCount=1;writes[1].descriptorType=vk::DescriptorType::eStorageImage;writes[1].pImageInfo=&ii;
 std::array<uint64_t,4> push={1,2,3,4};
 auto before=allocations.load();auto start=std::chrono::steady_clock::now();
 for(uint64_t i=1;i<=1536;++i) {
  Capture(i,i-1,pipeline,0xabc,writes,push,i%2,3,4,5,b,32,12,true);
  Life(4,1,Id(b),i,12,i,i-1);
 }
 auto ns=std::chrono::duration_cast<std::chrono::nanoseconds>(std::chrono::steady_clock::now()-start).count();
 assert(allocations.load()==before);
 assert(::lseek(fd,0,SEEK_CUR)==0 && Journal115::records.load()==0);
 Dispatch out{};
 for(size_t i=0;i<Capacity;++i) {
  assert(dispatches.Read(i,out));assert(out.serial>1024 && out.serial<=1536);
  assert(out.tick==out.serial && out.count==2 && out.shader==0xabc);
  assert(out.bindings[0].resource.offset==24 && out.bindings[0].resource.size==512);
  assert(out.bindings[0].resource.address==0x8000);
  assert(out.bindings[1].resource.parent==Id(im) && out.bindings[1].resource.parent_generation);
  assert(out.flags==DirectAddresses);assert(out.arguments.offset==32 && out.arguments.size==12);
 }
 bi.offset=999;ii.imageView=vk::ImageView{};push[0]=999;
 dispatches.Read(511,out);assert(out.bindings[0].resource.offset==24 && out.push[0]==1);
 // Oversized arrays and unknown identities are explicitly incomplete.
 std::array<vk::DescriptorBufferInfo,MaxBindings+1> many{};
 for(auto& x:many)x=bi;
 writes[0].pBufferInfo=many.data();writes[0].descriptorCount=many.size();
 Capture(1537,1536,pipeline,2,writes,push,false,1,1,1);
 dispatches.Read(0,out);assert(out.flags&Overflow);
 Create(1,Id(b),8192);auto g=Lookup(1,Id(b)).generation;assert(g>1);
 Life(2,1,Id(b));Life(3,1,Id(b));
 // Multiple publishers and readers must never observe a partially copied row.
 std::atomic<bool> stop{};
 std::thread reader([&]{Event e;while(!stop)for(size_t i=0;i<Capacity;++i)if(events.Read(i,e)&&e.serial && e.action==99)assert(e.resource.size==~e.resource.offset);});
 std::vector<std::thread> producers;
 for(unsigned t=0;t<4;++t)producers.emplace_back([t]{for(uint64_t i=0;i<10000;++i){Event e{.action=99,.resource={.offset=i+t*10000,.size=~(i+t*10000)}};events.Publish(e);}});
 for(auto& t:producers)t.join();stop=true;reader.join();
 // Exceptional dump persists the complete bounded tails; fsync completes here.
 Dump("test/DeviceLost/submit");Dump("test/DeviceLost/wait");Dump("test/DeviceLost/counter");Dump("test/BinkClose");
 assert(Journal115::io_errors.load()==4); // missing Journal115 fatal fd is visible
 std::printf("PASS wrap=1536 concurrent=40000 allocation_delta=0 ns_per_capture=%lld static_bytes=%zu generation=%llu drops=%llu\n",(long long)(ns/1536),sizeof(dispatches)+sizeof(events)+sizeof(registry),(unsigned long long)g,(unsigned long long)events.dropped.load());
 std::fflush(stdout);
 if(argc>2)for(;;)::pause();
}
