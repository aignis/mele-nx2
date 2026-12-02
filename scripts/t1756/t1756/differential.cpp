#include "renderer_lab_impl.h"
#include "t351_host_import.h"
#include <array>
#include <cassert>
#include <cstring>
#include <thread>
#include <iostream>
#include <random>
#include <chrono>
static std::array<unsigned char,65536> cpu{}, device{};
static bool fail_flush=false;
static unsigned calls=0;
static uint64_t digest=1469598103934665603ull, flushed_bytes=0;
static VkResult VKAPI_PTR flush(VkDevice,uint32_t count,const VkMappedMemoryRange* ranges) {
 ++calls;
 if(fail_flush){fail_flush=false;return VK_ERROR_DEVICE_LOST;}
 for(unsigned i=0;i<count;++i){auto r=ranges[i];assert(r.offset+r.size<=cpu.size());std::memcpy(device.data()+r.offset,cpu.data()+r.offset,r.size);flushed_bytes+=r.size;digest=(digest^r.offset)*1099511628211ull;digest=(digest^r.size)*1099511628211ull;}
 return VK_SUCCESS;
}
static void submit() {std::vector<T351::Range> local;assert(T351::FlushPending(local));T351::Submitted();}
static void expect(unsigned a,unsigned n){assert(std::memcmp(cpu.data()+a,device.data()+a,n)==0);}
int main(){
 dispatcher.vkFlushMappedMemoryRanges=flush;
 T351::imported.size=cpu.size();T351::imported.atom=64;
 RendererLabV1Snapshot s{};assert(renderer_lab_v1_snapshot(&s,sizeof s)==0);assert(s.active_options==0&&s.requested_options==0);
 assert(renderer_lab_v1_request(2)==-1);assert(renderer_lab_v1_snapshot(nullptr,sizeof s)==-1);assert(renderer_lab_v1_snapshot(&s,sizeof s-1)==-1);
 std::mt19937 rng(1756);
 const auto start=std::chrono::steady_clock::now();
 for(unsigned phase=0;phase<3;++phase){
  assert(renderer_lab_v1_request(phase==1?1:0)==0);
  assert(renderer_lab_v1_snapshot(&s,sizeof s)==0);assert(s.active_options==(phase==2?1:0));
  RendererLab1756::ApplyBoundary();
  // Live imported allocation stays identical across all transitions.
  for(unsigned i=0;i<2000;++i){
   unsigned a=(rng()%960)*64,n=1+rng()%1024;n=std::min(n,unsigned(cpu.size()-a));
   cpu[a]=static_cast<unsigned char>(i+phase+1);assert(T351::QueueFlush(a,n));
   assert(T351::QueueFlush(a+1,n-1)); // alias/overlap: exact same physical allocation
   cpu[a]=static_cast<unsigned char>(i+phase+3); // unnotified writer AFTER queue/classification
   submit();expect(a,n);
   // GPU changes + writeback/address reuse must not install a cross-submit clean entry.
   device[a]^=123;cpu[a]^=47;assert(T351::QueueFlush(a,n));submit();expect(a,n);
  }
  // Failure must retain pending ranges; submit failure must requeue even after flush.
  cpu[128]^=7;assert(T351::QueueFlush(128,64));std::vector<T351::Range> local;
  fail_flush=true;assert(!T351::FlushPending(local));submit();expect(128,64);
  cpu[256]^=9;assert(T351::QueueFlush(256,64));assert(T351::FlushPending(local));T351::SubmitFailed(local);cpu[256]^=19;submit();expect(256,64);
  assert(!T351::QueueFlush(cpu.size(),1));assert(T351::QueueFlush(0,0));
 }
 // Four concurrent producers, each with disjoint CPU bytes, common real queue.
 for(unsigned round=0;round<100;++round){std::vector<std::thread> writers;
  for(unsigned t=0;t<4;++t)writers.emplace_back([t,round]{for(unsigned i=0;i<128;++i){unsigned a=t*8192+i*64;cpu[a]=static_cast<unsigned char>(round+i);assert(T351::QueueFlush(a,64));}});
  for(auto& t:writers)t.join();submit();expect(0,32768);
 }
 const auto deterministic_digest=digest, deterministic_bytes=flushed_bytes;
 const auto deterministic_calls=calls;
 // Concurrent QueueFlush vs FlushPending: producers enqueue only; backing CPU
 // bytes are stable, so adapter memcpy cannot introduce a C++ data race.
 device.fill(0);cpu.fill(73);
 std::vector<std::thread> producers;
 for(unsigned t=0;t<4;++t)producers.emplace_back([t]{for(unsigned i=0;i<3000;++i)assert(T351::QueueFlush(t*8192+(i%128)*64,64));});
 for(unsigned i=0;i<2000;++i)submit();
 for(auto& t:producers)t.join();submit();expect(0,32768);
 std::thread toggler([]{for(unsigned i=0;i<100000;++i)assert(renderer_lab_v1_request(i&1)==0);});
 for(unsigned i=0;i<100000;++i){RendererLab1756::ApplyBoundary();assert(renderer_lab_v1_snapshot(&s,sizeof s)==0);assert(s.active_options<=1);}
 toggler.join();renderer_lab_v1_request(0);RendererLab1756::ApplyBoundary();renderer_lab_v1_snapshot(&s,sizeof s);
 assert(s.active_options==0&&s.omitted_bytes==0&&s.bytes_examined==0);
 std::cout<<"{\"digest\":"<<deterministic_digest<<",\"flushed_bytes\":"<<deterministic_bytes<<",\"calls\":"<<deterministic_calls<<",\"detection_ns\":"<<s.detection_ns<<",\"fallback_batches\":"<<s.evaluated_batches<<",\"elapsed_ns\":"<<std::chrono::duration_cast<std::chrono::nanoseconds>(std::chrono::steady_clock::now()-start).count()<<"}"<<std::endl;
}
