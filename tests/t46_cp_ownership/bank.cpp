// SPDX-License-Identifier: GPL-3.0-or-later
#include "env_prefix.h"
#include "t8_cp_guest_write.h"
#include "core/platform.h"
#include <sys/mman.h>
#include <sys/syscall.h>
#include <fstream>
#include <numeric>
#include <optional>
#include <vk_mem_alloc.h>
extern "C" void t37_execute_guest_store(void*,uint64_t,const void*);
namespace {
struct State {
 std::string kind,mode;
 VAddr target{},resource{};
 unsigned width{};
 std::atomic<bool> owner{},attempted{},stored{},writer_done{},irq{};
 std::atomic<unsigned> copies{},gds_copies{},cache_copies{},irq_count{};
 std::vector<u8> published;
 bool irq_data_ready{};
};
State s;
template<class F>void await(F f,const char* why){auto end=std::chrono::steady_clock::now()+std::chrono::seconds(8);while(!f()){check(std::chrono::steady_clock::now()<end,why);std::this_thread::yield();}}
std::vector<u32> packet(u32 opcode,std::initializer_list<u32> body){std::vector<u32> words{0xc0000000u|((u32(body.size())-1)<<16)|(opcode<<8)};words.insert(words.end(),body);return words;}
void append(std::vector<u32>& out,const std::vector<u32>& add){out.insert(out.end(),add.begin(),add.end());}
}
extern "C" void t37_before_try_write(uint64_t address,const void* data,uint64_t size){if(address==s.resource){check(size==4096 && static_cast<const u8*>(data)[0]==0x22,"real Vulkan readback source");++s.copies;}if(address==s.target && s.kind=="eop-cached" && size==128){check(size==128 && static_cast<const u8*>(data)[0]==0x77,"real cached-label readback");++s.cache_copies;std::fprintf(stderr,"T46_CACHE TryWriteBacking=1 bytes=128\n");}if(address==s.target && s.kind=="release-gds"){check(size==16 && static_cast<const u8*>(data)[0]==0x88,"real GDS readback source");++s.gds_copies;std::fprintf(stderr,"T46_GDS TryWriteBacking_before_IRQ=1 bytes=16\n");}}
extern "C" void t37_after_try_write(uint64_t){}
extern "C" void t46_cp_before_write(uint64_t address,uint64_t size,const char* route){
 if(address!=s.target)return;
 std::fprintf(stderr,"T46_CP begin route=%s address=%llx size=%llu tid=%ld\n",route,(unsigned long long)address,(unsigned long long)size,syscall(SYS_gettid));
 s.attempted.store(true,std::memory_order_release);
}
extern "C" void t46_cp_after_write(uint64_t address,uint64_t size,const char* route){
 if(address!=s.target)return;
 s.published.assign(reinterpret_cast<const u8*>(address),reinterpret_cast<const u8*>(address)+std::min<uint64_t>(size,128));
 std::fprintf(stderr,"T46_CP stored route=%s size=%llu\n",route,(unsigned long long)size);
 s.stored.store(true,std::memory_order_release);
}
int main(int argc,char** argv){
 std::setvbuf(stdout,nullptr,_IONBF,0);std::setvbuf(stderr,nullptr,_IONBF,0);
 try{
  check(argc==3,"usage bank kind fixed|negative|gate|gate-negative");s.kind=argv[1];s.mode=argv[2];const bool gate_case=s.mode.starts_with("gate");const bool cached=s.kind=="eop-cached";
  if(cached)EmulatorSettings.SetReadbacksMode(GpuReadbacksMode::Precise);
  auto* e=new Env;s.target=e->arena_base+0x00a00058;s.resource=e->arena_base+0x00400000;
  std::memset(reinterpret_cast<void*>(s.resource),0x11,4096);std::memset(reinterpret_cast<void*>(s.target),0x11,256);
  e->on_gpu([&]{auto& bc=e->rasterizer->GetBufferCache();auto [b,off]=bc.ObtainBuffer(s.resource,4096,true);b->Fill(off,4096,0x22222222);});
  e->rasterizer->GetBufferCache().ReadMemory(s.resource,4096);
  check(s.copies==1 && *reinterpret_cast<u8*>(s.resource)==0x22,"real T37 backing readback missing");
  std::array<u8,16> guest{};for(unsigned i=0;i<16;i++)guest[i]=0xa0+i;
  std::vector<u8> expected(128,cached?0x77:0x11);if(!gate_case && !cached)std::copy(guest.begin(),guest.end(),expected.begin());
  if(cached)e->on_gpu([&]{auto [b,off]=e->rasterizer->GetBufferCache().ObtainBuffer(s.target,128,true);b->Fill(off,128,0x77777777);});
  const u64 label=0x1122334455667788ULL;auto put=[&](u64 value,unsigned width){s.width=width;std::memcpy(expected.data(),&value,width);};
  bool compute=s.kind.starts_with("release") || s.kind=="asc-write" || s.kind=="read-pointer";
  bool wants_irq=s.kind.starts_with("eop") || s.kind.starts_with("release");
  std::vector<u32> dcb,ccb;
  if(s.kind.starts_with("eop")){
   unsigned select=s.kind=="eop32"?1:(s.kind=="eop64" || cached)?2:s.kind=="eop-clock"?3:s.kind=="eop-perf"?4:0;
   unsigned interrupt=select?2:1;
   dcb=packet(0x47,{0x504,u32(s.target),u32(s.target>>32)|(select<<29)|(interrupt<<24),u32(label),u32(label>>32)});
   if(select==1)put(u32(label),4);else if(select==2)put(label,8);else s.width=select?8:0;
  }else if(s.kind=="eos32" || s.kind=="eos-gds"){
   bool gds=s.kind=="eos-gds";dcb=packet(0x48,{0x630,u32(s.target),u32(s.target>>32)|((gds?1u:2u)<<29),gds?0x10000u:u32(label)});put(gds?0x55667788u:u32(label),4);
  }else if(s.kind=="occlusion"){
   dcb=packet(0x46,{0x139,u32(s.target),u32(s.target>>32)});s.width=120;
   for(unsigned i=0;i<8;i++){u64 counter=0x8000000000000000ULL;std::memcpy(expected.data()+i*16,&counter,8);}
  }else if(s.kind.starts_with("release")){
   unsigned select=s.kind=="release32"?1:s.kind=="release64"?2:s.kind=="release-clock"?3:s.kind=="release-perf"?4:5;
   dcb=packet(0x49,{0x504,(select<<29)|(2u<<24),u32(s.target),u32(s.target>>32),select==5?0x00040000u:u32(label),u32(label>>32)});
   if(select==1)put(u32(label),4);else if(select==2)put(label,8);else if(select==5){s.width=16;std::fill(expected.begin(),expected.begin()+16,0x88);}else s.width=8;
  }else if(s.kind=="gfx-write" || s.kind=="asc-write"){
   dcb=packet(0x37,{0x500,u32(s.target),u32(s.target>>32),0x55555555,0x55555555,0x55555555,0x55555555});s.width=16;std::fill(expected.begin(),expected.begin()+16,0x55);
  }else if(s.kind=="ce-dump"){
   dcb=packet(0x10,{0});append(ccb,packet(0x81,{0,0x55555555,0x55555555,0x55555555,0x55555555}));append(ccb,packet(0x83,{0,4,u32(s.target),u32(s.target>>32)}));s.width=16;std::fill(expected.begin(),expected.begin()+16,0x55);
  }else if(s.kind.starts_with("sem-")){
   bool wait=s.kind=="sem-wait";u32 signal=s.kind=="sem-write"?1:0;dcb=packet(0x39,{u32(s.target),u32(s.target>>32)|(signal<<20)|((wait?7u:6u)<<29)});
   u64 value;std::memcpy(&value,guest.data(),8);put(wait?value-1:s.kind=="sem-write"?1:value+1,8);
  }else if(s.kind=="read-pointer"){
   dcb=packet(0x10,{0});u32 value;std::memcpy(&value,guest.data(),4);put((value+2)%1024,4);
  }else if(s.kind=="host-fill" || s.kind=="host-copy"){
   s.width=16;std::fill(expected.begin(),expected.begin()+16,0x55);
  }else check(false,"unknown case");
  bool direct_gds=s.kind=="release-gds";
  if(s.kind=="eos-gds" || direct_gds)e->on_gpu([&]{e->rasterizer->GetBufferCache().FillBuffer(0,16,direct_gds?0x88888888:0x55667788,true);});
  auto irq_type=compute?Platform::InterruptId::Compute0RelMem:Platform::InterruptId::GfxEop;
  if(wants_irq)e->on_gpu([&]{Platform::IrqC::Instance()->RegisterOnce(irq_type,[&](auto){
   // A handler may acquire ownership itself: publication must have released it.
   auto token=lift_vc_memory_write_acquire(s.target,std::max(s.width,1u));check(token,"IRQ handler lease");
   s.irq_data_ready=*reinterpret_cast<const u8*>(s.resource)==0x22;
   if(cached)s.irq_data_ready &= s.cache_copies==1;
   if(direct_gds)s.irq_data_ready &= s.gds_copies==1 && std::memcmp(reinterpret_cast<const void*>(s.target),expected.data(),16)==0;
   if(s.width && !s.published.empty())s.irq_data_ready &= std::memcmp(reinterpret_cast<const void*>(s.target),s.published.data(),std::min<unsigned>(s.width,s.published.size()))==0;
   lift_vc_memory_write_release(token);++s.irq_count;s.irq.store(true,std::memory_order_release);
   std::fprintf(stderr,"T46_IRQ data_then_label=%u\n",unsigned(s.irq_data_ready));
  });});
  std::optional<std::jthread> writer;
  const bool use_owner=!gate_case && !cached && !direct_gds && s.kind!="eop-irq-only";
  if(use_owner){
   void* code=mmap(reinterpret_cast<void*>(0x110000),4096,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_ANONYMOUS|MAP_FIXED_NOREPLACE,-1,0);check(code==reinterpret_cast<void*>(0x110000),"guest code page");
   const u8 bytes[]={0xc5,0xf8,0x11,0x44,0x2f,0x14,0xc3};std::memcpy(static_cast<u8*>(code)+0x912,bytes,7);check(!mprotect(code,4096,PROT_READ|PROT_EXEC),"guest RX");
   writer.emplace([&]{T8::GuestWriteLease lease(s.target,16);s.owner.store(true,std::memory_order_release);await([]{return s.attempted.load(std::memory_order_acquire);},"CP never attempted write");
    if(s.mode=="fixed"){await([]{return T8::GuestWriteLeases().Waiting()!=0;},"CP not blocked by guest reservation");}
    else await([]{return s.stored.load(std::memory_order_acquire);},"negative CP did not store outside owner lease");
    t37_execute_guest_store(reinterpret_cast<void*>(s.target-0x58),0x44,guest.data());s.writer_done.store(true,std::memory_order_release);std::fprintf(stderr,"T46_GUEST wrote_pc_110912=1 owns_first=1\n");
   });await([]{return s.owner.load(std::memory_order_acquire);},"owner lease missing");
  }
  // A separate gate case below proves actual GPU completion before publication/IRQ.
  vk::Semaphore semaphore{};std::unique_ptr<VideoCore::Buffer> marker;std::optional<std::jthread> release;bool premature=false;
  if(gate_case){
   vk::SemaphoreTypeCreateInfo type{.semaphoreType=vk::SemaphoreType::eTimeline,.initialValue=0};semaphore=Vulkan::Check(e->instance->GetDevice().createSemaphore(vk::SemaphoreCreateInfo{.pNext=&type}));
   marker=std::make_unique<VideoCore::Buffer>(*e->instance,*e->scheduler,VideoCore::MemoryUsage::Download,0,vk::BufferUsageFlagBits::eTransferDst,64);std::memset(marker->mapped_data.data(),0,64);vmaFlushAllocation(e->instance->GetAllocator(),marker->buffer.allocation,0,64);
   e->on_gpu([&]{e->scheduler->EndRendering();auto cmd=e->scheduler->CommandBuffer();cmd.fillBuffer(marker->Handle(),0,64,0x44332211);const vk::BufferMemoryBarrier2 barrier{.srcStageMask=vk::PipelineStageFlagBits2::eTransfer,.srcAccessMask=vk::AccessFlagBits2::eTransferWrite,.dstStageMask=vk::PipelineStageFlagBits2::eHost,.dstAccessMask=vk::AccessFlagBits2::eHostRead,.buffer=marker->Handle(),.offset=0,.size=64};cmd.pipelineBarrier2(vk::DependencyInfo{.bufferMemoryBarrierCount=1,.pBufferMemoryBarriers=&barrier});Vulkan::SubmitInfo info{};info.AddWait(semaphore,1);e->scheduler->Flush(info);});
   release.emplace([&]{auto deadline=std::chrono::steady_clock::now()+std::chrono::milliseconds(150);while(!(wants_irq?s.irq.load(std::memory_order_acquire):s.stored.load(std::memory_order_acquire)) && std::chrono::steady_clock::now()<deadline)std::this_thread::yield();
    premature=wants_irq?s.irq.load(std::memory_order_acquire):s.stored.load(std::memory_order_acquire);if(premature){check(Vulkan::Check(e->instance->GetDevice().getSemaphoreCounterValue(semaphore))==0,"gate unexpectedly open");vmaInvalidateAllocation(e->instance->GetAllocator(),marker->buffer.allocation,0,64);check(*reinterpret_cast<u32*>(marker->mapped_data.data())==0,"GPU data unexpectedly ready");std::fprintf(stderr,"T46_NEGATIVE publication_before_gpu=1 irq=%u marker=0\n",unsigned(wants_irq));}
    Vulkan::Check(e->instance->GetDevice().signalSemaphore(vk::SemaphoreSignalInfo{.semaphore=semaphore,.value=1}));
   });
  }
  if(s.kind=="host-fill")e->on_gpu([&]{e->rasterizer->GetBufferCache().FillBuffer(s.target,16,0x55555555,false);});
  else if(s.kind=="host-copy"){
   auto src=s.target+0x10000;std::memset(reinterpret_cast<void*>(src),0x55,16);e->on_gpu([&]{e->rasterizer->GetBufferCache().CopyBuffer(s.target,src,16,false,false);});
  }else if(compute){
   auto id=e->gpu->asc_queues.insert();check(id.index==0,"ASC queue index");auto& q=e->gpu->asc_queues[id];q={};q.map_addr=reinterpret_cast<VAddr>(dcb.data());q.ring_size_dw=1024;q.pipe_id=0;q.read_addr=reinterpret_cast<u32*>(s.kind=="read-pointer"?s.target:s.target+0x20000);if(s.kind!="read-pointer")*q.read_addr=0;
   e->gpu->SubmitAsc(1,dcb);
  }else e->gpu->SubmitGfx(dcb,ccb);
  e->drain();if(writer)writer->join();if(release)release->join();
  if(wants_irq)check(s.irq_count==1 && (s.mode=="negative" || s.irq_data_ready),"IRQ order or count");
  if(gate_case){
   vmaInvalidateAllocation(e->instance->GetAllocator(),marker->buffer.allocation,0,64);check(*reinterpret_cast<u32*>(marker->mapped_data.data())==0x44332211,"GPU marker not retired");
   check(premature==(s.mode=="gate-negative"),"GPU publication negative not distinguished");marker.reset();e->instance->GetDevice().destroySemaphore(semaphore);
   std::fprintf(stderr,"T46_RESULT gate=%s premature=%u\n",s.mode.c_str(),unsigned(premature));Common::Log::Flush();std::fflush(nullptr);::_exit(premature?42:0);
  }
  std::vector<u8> actual(128);std::memcpy(actual.data(),reinterpret_cast<const void*>(s.target),128);
  if(s.kind.find("clock")!=std::string::npos || s.kind.find("perf")!=std::string::npos){check(s.published.size()==8,"clock width");std::copy(s.published.begin(),s.published.end(),expected.begin());}
  const auto difference=std::inner_product(actual.begin(),actual.end(),expected.begin(),0u,std::plus<>(),std::not_equal_to<>());
  std::ofstream("final.bin",std::ios::binary).write(reinterpret_cast<const char*>(actual.data()),actual.size());std::ofstream("expected.bin",std::ios::binary).write(reinterpret_cast<const char*>(expected.data()),expected.size());
  const bool negative=s.mode=="negative";check((difference!=0)==negative,"ownership order result");
  std::fprintf(stderr,"T46_RESULT case=%s mode=%s mismatch=%u gpu_readbacks=%u irq=%u\n",s.kind.c_str(),s.mode.c_str(),difference,s.copies.load(),s.irq_count.load());
  Common::Log::Flush();std::fflush(nullptr);::_exit(negative?42:0);
 }catch(const std::exception& error){std::fprintf(stderr,"T46_FAIL %s\n",error.what());std::fflush(nullptr);::_exit(1);}
}
