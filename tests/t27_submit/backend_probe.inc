
// Test-only code appended to a private backend.cpp; never linked into the NRO.
#include <future>
#include <chrono>
#include <thread>
namespace {
struct T27Gate {
 vk::Device device;
 vk::Semaphore semaphore;
 bool owns=true;
 explicit T27Gate(Context& c):device(c.instance->GetDevice()) {
  vk::SemaphoreTypeCreateInfo type{.semaphoreType=vk::SemaphoreType::eTimeline,.initialValue=0};
  semaphore=Vulkan::Check(device.createSemaphore(vk::SemaphoreCreateInfo{.pNext=&type}));
  run_on_gpu(c,[&]{Vulkan::SubmitInfo info{};info.AddWait(semaphore,1);c.scheduler->Flush(info);});
 }
 void release(){Vulkan::Check(device.signalSemaphore(vk::SemaphoreSignalInfo{.semaphore=semaphore,.value=1}));}
 ~T27Gate(){if(owns)device.destroySemaphore(semaphore);}
};
}
extern "C" void t27_queue_probe(uint64_t guest_address){
 const bool async=T8::AsyncSubmitEnabled();
 auto& c=active();
 std::array<uint8_t,64> expected{};
 std::memcpy(expected.data(),reinterpret_cast<const void*>(guest_address),expected.size());
 auto readback=std::make_unique<VideoCore::Buffer>(*c.instance,*c.scheduler,VideoCore::MemoryUsage::Download,0,vk::BufferUsageFlagBits::eTransferDst,expected.size());
 T27Gate gate(c);
 if(!async)gate.release();
 run_on_gpu(c,[&]{
  auto [buffer,offset]=c.rasterizer->GetBufferCache().ObtainBuffer(guest_address,expected.size(),false);
  auto cmd=c.scheduler->CommandBuffer();
  const vk::BufferMemoryBarrier2 barrier{.srcStageMask=vk::PipelineStageFlagBits2::eAllCommands,.srcAccessMask=vk::AccessFlagBits2::eMemoryWrite,.dstStageMask=vk::PipelineStageFlagBits2::eTransfer,.dstAccessMask=vk::AccessFlagBits2::eTransferRead,.buffer=buffer->Handle(),.offset=offset,.size=expected.size()};
  cmd.pipelineBarrier2(vk::DependencyInfo{.bufferMemoryBarrierCount=1,.pBufferMemoryBarriers=&barrier});
  cmd.copyBuffer(buffer->Handle(),readback->Handle(),vk::BufferCopy{.srcOffset=offset,.dstOffset=0,.size=expected.size()});
  c.scheduler->Flush();
 });
 std::array<u32,2> words{0xc0001000,0};
 LiftVcSpan span{guest_address,words.data(),u32(words.size())};
 require(lift_vc_submit_gfx(&span,1,nullptr,0)==0,"first gated submit");
 require(lift_vc_submit_gfx(&span,1,nullptr,0)==0,"second gated submit");
 if(async)require(c.in_flight.Size()==2,"expected full queue");
 if(async)require(Vulkan::Check(gate.device.getSemaphoreCounterValue(gate.semaphore))==0,"gate unexpectedly signalled");
 std::array<uint8_t,64> poison{};poison.fill(0xA5);
 require(Core::Memory::Instance()->TryWriteBacking(reinterpret_cast<void*>(guest_address),poison.data(),poison.size()),"rewrite while GPU blocked");
 if(async)std::fprintf(stderr,"T27_TEST guest_progress_while_gpu_blocked=1 pending=2\n");
 auto third=std::async(std::launch::async,[&]{return lift_vc_submit_gfx(&span,1,nullptr,0);});
 if(async){require(third.wait_for(std::chrono::milliseconds(50))==std::future_status::timeout,"full queue did not block");gate.release();}
 require(third.get()==0,"third submit failed");c.drain();
 vmaInvalidateAllocation(c.instance->GetAllocator(),readback->buffer.allocation,0,expected.size());
 require(std::memcmp(readback->mapped_data.data(),expected.data(),expected.size())==0,"captured resource changed after guest rewrite");
 require(Core::Memory::Instance()->TryWriteBacking(reinterpret_cast<void*>(guest_address),expected.data(),expected.size()),"restore guest input");
 {std::FILE* f=std::fopen("t27-snapshot.bin","wb");require(f,"snapshot output");std::fwrite(readback->mapped_data.data(),1,expected.size(),f);std::fclose(f);}
 std::fprintf(stderr,"T27_TEST resource_bytes_while_blocked=PASS bytes=64\n");
 std::vector<int> callbacks;
 run_on_gpu(c,[&]{c.scheduler->DeferOperation([&]{callbacks.push_back(1);});c.scheduler->DeferOperation([&]{callbacks.push_back(2);});});
 c.drain();require(callbacks==std::vector<int>({1,2}),"callback order or duplicate");
 std::fprintf(stderr,"T27_TEST backpressure=PASS callbacks=1,2\n");
 {
  T27Gate fence_gate(c);
  if(!async)fence_gate.release();
  std::array<u32,11> packets{0xc0033700,0x500,u32(guest_address),u32(guest_address>>32),0x11223344,
   0xc0044700,0,u32(guest_address+4),u32((guest_address+4)>>32)|(1u<<29),0x55667788,0};
  LiftVcSpan fence_span{guest_address,packets.data(),u32(packets.size())};
  auto fence=std::async(std::launch::async,[&]{return lift_vc_submit_gfx(&fence_span,1,nullptr,0);});
  if(async){require(fence.wait_for(std::chrono::milliseconds(50))==std::future_status::timeout,"guest label returned ahead of GPU");fence_gate.release();}
 require(fence.get()==0,"fence submit failed");
  auto* labels=reinterpret_cast<const u32*>(guest_address);
  require(labels[0]==0x11223344 && labels[1]==0x55667788 && c.in_flight.Size()==0,"label values or missing drain");
  require(Core::Memory::Instance()->TryWriteBacking(reinterpret_cast<void*>(guest_address),expected.data(),expected.size()),"restore labels");
 }
 std::fprintf(stderr,"T27_TEST write_data_eop=PASS bytes=4433221188776655\n");
}
extern "C" void t27_close_probe(uint64_t guest_address){
 if(!T8::AsyncSubmitEnabled()){lift_vc_shutdown();return;}
 auto& c=active();T27Gate gate(c);
 run_on_gpu(c,[&]{c.scheduler->DeferOperation([device=gate.device,sem=gate.semaphore]{device.destroySemaphore(sem);});});
 gate.owns=false;
 std::array<u32,2> words{0xc0001000,0};LiftVcSpan span{guest_address,words.data(),2};
 require(lift_vc_submit_gfx(&span,1,nullptr,0)==0,"close queued submit");
 std::thread release([&]{std::this_thread::sleep_for(std::chrono::milliseconds(50));gate.release();});
 lift_vc_shutdown();release.join();
 LiftVcShutdownStatus status{};
 require(lift_vc_shutdown_snapshot(&status) && status.drain_completed && !status.resources_abandoned,"close drain incomplete");
 std::fprintf(stderr,"T27_TEST shutdown_pending=PASS\n");
}
