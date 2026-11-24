
// Diagnostic-only appendage to the frozen backend; never built into an NRO.
#include <thread>
#include <chrono>
#include <atomic>
struct T32GateState {
 vk::Device device;
 vk::Semaphore semaphore;
 std::unique_ptr<VideoCore::Buffer> marker;
 std::jthread observer;
 std::atomic<bool> returned{},early{},detected{};
 ~T32GateState(){if(observer.joinable())observer.join();marker.reset();device.destroySemaphore(semaphore);}
};
static std::unique_ptr<T32GateState> t32_gate;
extern "C" void t32_before_submit(){
 const u64 zero=0;
 if(!Core::Memory::Instance()->TryWriteBacking(reinterpret_cast<void*>(0x40131020ULL),&zero,8))std::memcpy(reinterpret_cast<void*>(0x40131020ULL),&zero,8);
}
extern "C" void t32_arm_terminal_gate(){
 require(!t32_gate,"terminal gate armed twice");
 auto& c=active();auto state=std::make_unique<T32GateState>();state->device=c.instance->GetDevice();
 vk::SemaphoreTypeCreateInfo type{.semaphoreType=vk::SemaphoreType::eTimeline,.initialValue=0};
 state->semaphore=Vulkan::Check(state->device.createSemaphore(vk::SemaphoreCreateInfo{.pNext=&type}));
 state->marker=std::make_unique<VideoCore::Buffer>(*c.instance,*c.scheduler,VideoCore::MemoryUsage::Download,0,vk::BufferUsageFlagBits::eTransferDst,64);
 std::memset(state->marker->mapped_data.data(),0,64);
 vmaFlushAllocation(c.instance->GetAllocator(),state->marker->buffer.allocation,0,64);
 c.scheduler->EndRendering();auto cmd=c.scheduler->CommandBuffer();
 std::fprintf(stderr,"T32_GATE tick=%llu cb=%llx\n",(unsigned long long)c.scheduler->CurrentTick(),(unsigned long long)std::bit_cast<u64>(VkCommandBuffer(cmd)));
 cmd.fillBuffer(state->marker->Handle(),0,64,0x11223344);
 const vk::BufferMemoryBarrier2 barrier{.srcStageMask=vk::PipelineStageFlagBits2::eTransfer,.srcAccessMask=vk::AccessFlagBits2::eTransferWrite,.dstStageMask=vk::PipelineStageFlagBits2::eHost,.dstAccessMask=vk::AccessFlagBits2::eHostRead,.buffer=state->marker->Handle(),.offset=0,.size=64};
 cmd.pipelineBarrier2(vk::DependencyInfo{.bufferMemoryBarrierCount=1,.pBufferMemoryBarriers=&barrier});
 Vulkan::SubmitInfo info{};info.AddWait(state->semaphore,1);c.scheduler->Flush(info);
 t32_gate=std::move(state);auto* gate=t32_gate.get();
 std::fprintf(stderr,"T32_GATE armed before actual frame-label EOP, GPU marker pending\n");
 gate->observer=std::jthread([gate,allocator=c.instance->GetAllocator()]{
  const auto until=std::chrono::steady_clock::now()+std::chrono::milliseconds(250);
  while(!gate->returned.load(std::memory_order_acquire) && std::chrono::steady_clock::now()<until)std::this_thread::yield();
  if(gate->returned.load(std::memory_order_acquire)){
   gate->early=true;
   vmaInvalidateAllocation(allocator,gate->marker->buffer.allocation,0,64);
   u64 label{};u32 marker{};std::memcpy(&label,reinterpret_cast<const void*>(0x40131020ULL),8);std::memcpy(&marker,gate->marker->mapped_data.data(),4);
   const bool held=Vulkan::Check(gate->device.getSemaphoreCounterValue(gate->semaphore))==0;
   gate->detected=held && label==0x695 && marker==0;
   std::fprintf(stderr,"T32_OBSERVE after_return held=%u label=%llx marker=%x premature=%u\n",unsigned(held),(unsigned long long)label,marker,unsigned(gate->detected.load()));
  }
  Vulkan::Check(gate->device.signalSemaphore(vk::SemaphoreSignalInfo{.semaphore=gate->semaphore,.value=1}));
 });
}
extern "C" int t32_after_submit(){
 require(bool(t32_gate),"actual terminal label was not visited");
 auto& c=active();t32_gate->returned.store(true,std::memory_order_release);t32_gate->observer.join();
 // Even the deliberately broken control drains before destroying any resources.
 c.drain();vmaInvalidateAllocation(c.instance->GetAllocator(),t32_gate->marker->buffer.allocation,0,64);
 u64 label{};u32 marker{};std::memcpy(&label,reinterpret_cast<const void*>(0x40131020ULL),8);std::memcpy(&marker,t32_gate->marker->mapped_data.data(),4);
 require(label==0x695 && marker==0x11223344,"post-drain data/label mismatch");
#ifdef T32_NEGATIVE
 require(t32_gate->early && t32_gate->detected,"negative did not expose premature completion");
 std::fprintf(stderr,"T32_NEGATIVE_DETECTED actual_EOP_label_ahead_of_GPU=1\n");
 t32_gate.reset();return 1;
#else
 require(!t32_gate->early,"frozen producer escaped while GPU retained");
 std::fprintf(stderr,"T32_POSITIVE producer_blocked=1 after_return_label=695 marker=11223344\n");
 t32_gate.reset();return 0;
#endif
}
