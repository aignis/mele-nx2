#include "t514_budget.h"
#include "t198_prealloc_drain.h"
#include <cassert>
#include <chrono>
#include <thread>
#include <vector>
#include <cstdio>
#include <limits>
static thread_local unsigned driver_calls;
static std::atomic<unsigned> actual_calls{}, dumps{};
static thread_local bool fail_driver;
static uint64_t free_total, free_host;
namespace Blackbox116 { template<class F> void Dump(const char*,F,bool) { ++dumps; } }
namespace T881 { void Observe(uint64_t,uint32_t,int,bool,uint64_t) {} }
void t537_allocate(uint64_t,uint32_t,int32_t,uint64_t) {}
void record(const char*,const char*,bool) {}
static VkResult driver(VkDevice,const VkMemoryAllocateInfo*,const VkAllocationCallbacks*,VkDeviceMemory* m) {
 ++actual_calls; *m=fail_driver?VK_NULL_HANDLE:(VkDeviceMemory)123;return fail_driver?VK_ERROR_OUT_OF_DEVICE_MEMORY:VK_SUCCESS;
}
static void free_driver(VkDevice,VkDeviceMemory,const VkAllocationCallbacks*) {
 auto s=T514::Capture();assert(s.total_committed==free_total && s.host_visible_committed==free_host);
}
static PFN_vkAllocateMemory allocate_real=driver;
#include "allocate_body.h"
static constexpr uint64_t MiB=1024*1024;
static void empty() { auto s=T514::Capture();assert(!s.total_committed && !s.host_visible_committed && !s.accounting_errors); }
int main() {
 assert(!T514::Reserve(1,0));
 uint32_t flags[]={6,1,2,7,0};
 assert(!T514::Configure(33,flags));assert(T514::Configure(5,flags));assert(!T514::Configure(5,flags));
 auto s=T514::Capture();assert(s.total_limit==3200*MiB && s.host_visible_limit==2300*MiB && s.host_visible_type_bits==13);
 for(unsigned host: {0u,2u,3u}) {
  assert(T514::Reserve(2300*MiB,host));assert(!T514::Reserve(1,host));
  assert(T514::Reserve(900*MiB,1));assert(!T514::Reserve(1,4));
  s=T514::Capture();assert(s.total_committed==3200*MiB && s.host_visible_committed==2300*MiB);
  T514::Release(2300*MiB,host);T514::Release(900*MiB,1);empty();
 }
 for(unsigned type:{1u,4u}) {assert(T514::Reserve(3200*MiB,type));assert(!T514::Reserve(1,0));T514::Release(3200*MiB,type);empty();}
 assert(!T514::Reserve(std::numeric_limits<uint64_t>::max(),1));assert(!T514::Reserve(1,5));assert(!T514::Reserve(1,32));
 assert(T514::Reserve(0,0));T514::Release(0,0);empty();
 T514::enabled=true;T198::WrapFree(free_driver);
 for(unsigned type:{0u,1u,2u,3u,4u}) {
  VkMemoryAllocateInfo info{VK_STRUCTURE_TYPE_MEMORY_ALLOCATE_INFO};info.allocationSize=13*MiB;info.memoryTypeIndex=type;VkDeviceMemory m{};
  fail_driver=true;assert(allocate_trace({},&info,nullptr,&m)==VK_ERROR_OUT_OF_DEVICE_MEMORY);empty();
  fail_driver=false;assert(allocate_trace({},&info,nullptr,&m)==VK_SUCCESS);
  T198::allocated({},type,m,info.allocationSize,nullptr);T198::freeing({},type,m,info.allocationSize,nullptr);
  free_total=info.allocationSize;free_host=(flags[type]&2)?free_total:0;
  T198::free_memory({},m,nullptr);empty();assert(!T198::Capture().live);
 }
 assert(T198::Capture().returned==65*MiB && !T198::Capture().errors);
 assert(T514::Reserve(2300*MiB,0));
 VkMemoryAllocateInfo denied{VK_STRUCTURE_TYPE_MEMORY_ALLOCATE_INFO};denied.allocationSize=1;denied.memoryTypeIndex=2;
 VkDeviceMemory m=(VkDeviceMemory)999;auto calls=actual_calls.load();assert(allocate_trace({},&denied,nullptr,&m)==VK_ERROR_OUT_OF_DEVICE_MEMORY);assert(m==VK_NULL_HANDLE && actual_calls==calls);
 T514::Release(2300*MiB,0);empty();assert(dumps==6);
 std::vector<std::thread> failures;
 for(unsigned j=0;j<12;++j) failures.emplace_back([j]{
  fail_driver=true;
  for(unsigned i=0;i<2000;++i) {
   VkMemoryAllocateInfo info{VK_STRUCTURE_TYPE_MEMORY_ALLOCATE_INFO};info.allocationSize=97*MiB;info.memoryTypeIndex=j%5;VkDeviceMemory m{};
   assert(allocate_trace({},&info,nullptr,&m)==VK_ERROR_OUT_OF_DEVICE_MEMORY);
  }
 });
 for(auto& t:failures)t.join();empty();assert(actual_calls==24010 && dumps==24006);
 std::atomic<bool> done{};std::atomic<uint64_t> accepted{},rejected{},samples{};
 std::thread reader([&]{while(!done.load()){T514BudgetSnapshot v{};assert(!t514_budget_snapshot(1,sizeof v,&v));assert(v.total_committed<=v.total_limit && v.host_visible_committed<=v.host_visible_limit && v.host_visible_committed<=v.total_committed);++samples;}});
 std::vector<std::thread> workers;
 for(unsigned j=0;j<12;++j) workers.emplace_back([&,j]{for(unsigned i=0;i<20000;++i){unsigned type=(j+i)%5;uint64_t n=(97+(i%400))*MiB;if(T514::Reserve(n,type)){++accepted;std::this_thread::yield();T514::Release(n,type);}else ++rejected;}});
 for(auto& t:workers)t.join();done=true;reader.join();empty();
 T514BudgetSnapshot v{};assert(!t514_budget_snapshot(1,sizeof v,&v));assert(t514_budget_snapshot(2,sizeof v,&v)==-1);assert(t514_budget_snapshot(1,sizeof v-1,&v)==-1);assert(t514_budget_snapshot(1,sizeof v,nullptr)==-1);
 assert(accepted && rejected && samples);
 static_assert(sizeof(T514BudgetSnapshot)==72);
 assert(T514::Reserve(10,0));
 T514::Release(11,0);T514::Release(1,1);T514::Release(1,99);
 s=T514::Capture();assert(s.total_committed==10 && s.host_visible_committed==10 && s.accounting_errors==3);
 T514::Release(10,0);s=T514::Capture();assert(!s.total_committed && !s.host_visible_committed);
 printf("PASS reservations=%llu rejected=%llu coherent_samples=%llu driver_calls=%u dumps=%u returned=%llu\n",(unsigned long long)accepted.load(),(unsigned long long)rejected.load(),(unsigned long long)samples.load(),actual_calls.load(),dumps.load(),(unsigned long long)T198::Capture().returned);
}
