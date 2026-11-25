"""Opt-in completion publication on top of T81; global activation stays off."""
from pathlib import Path
import sys
source=Path(sys.argv[1]);pm4=Path(sys.argv[2]);out=Path(sys.argv[3]);out.mkdir(exist_ok=False,parents=True)
cp=(source/'src/video_core/amdgpu/liverpool.cpp').read_text()
cp='#include "t8_cp_completion.h"\n'+cp
cp=cp.replace('namespace AmdGpu {','''namespace AmdGpu {
static uint64_t CompletionAddress(const void*p){
#ifdef __SWITCH__
 return T8::GuestOffset(p);
#else
 return reinterpret_cast<uintptr_t>(p);
#endif
}
#ifdef T85_COMPLETION_TEST
extern "C" void t85_completion_ready(const char*);
extern "C" void t85_completion_written(const char*,uint64_t,uint32_t);
extern "C" void t85_signal(uint64_t,uint32_t);
extern "C" void t85_publication_gate();
#endif
''')
def end(text,start):
 i=text.index('{',start)+1;n=1
 while n:
  if text[i]=='{':n+=1
  elif text[i]=='}':n-=1
  i+=1
 return i
for op,typ,yld in [('EventWriteEos','PM4CmdEventWriteEos','YIELD_GFX()'),('EventWriteEop','PM4CmdEventWriteEop','YIELD_GFX()'),('ReleaseMem','PM4CmdReleaseMem','YIELD_ASC(vqid)')]:
 sig='case PM4ItOpcode::'+op+': {';start=0;count=0
 while (a:=cp.find(sig,start))>=0:
  b=end(cp,a)
  addr='packet.Address()' if op=='EventWriteEos' else 'packet.Address<u32>()' if op=='EventWriteEop' else 'packet.Address<void*>()'
  size='4u' if op=='EventWriteEos' else '(packet.data_sel==DataSelect::None?0u:packet.data_sel==DataSelect::Data32Low?4u:8u)' if op=='EventWriteEop' else '(packet.data_sel==DataSelect::GdsMemStore?uint32_t(packet.num_dw)*4u:packet.data_sel==DataSelect::Data32Low?4u:8u)'
  body=sig+'\n const '+typ+' packet=*reinterpret_cast<const '+typ+'*>(header);\n const uint64_t address=CompletionAddress('+addr+');\n const uint32_t bytes='+size+';\n auto completion=std::make_shared<T8::CpCompletion>(address,bytes,"CP '+op+' publication");\n'
  body+=''' if(rasterizer){rasterizer->ProcessDownloadImages();rasterizer->QueueCpCompletionReady(completion);}else completion->MarkReady();
 while(!completion->Ready()){YIELD;}
#ifdef T85_COMPLETION_TEST
 t85_completion_ready("OP");
#endif
 const auto publish=[&]{
#ifdef T85_COMPLETION_TEST
 if(rasterizer)t85_publication_gate();
#endif
 const auto write=[&](void*target,u64 data,u32 size){
  auto*memory=Core::Memory::Instance();
  if(!memory->TryWriteBacking(target,&data,size))memcpy(target,&data,size);
  if(rasterizer)rasterizer->InvalidateMemory(CompletionAddress(target),size);
 };
'''.replace('YIELD',yld).replace('"OP"','"'+op+'"')
  if op=='EventWriteEos':
   body+=''' packet.SignalFence(write);
 if(packet.command==PM4CmdEventWriteEos::Command::GdsStore){ASSERT(packet.size==1);if(rasterizer){auto value=rasterizer->ReadCpGds(packet.gds_index,1)[0];write(packet.Address(),value,4);}}
'''
  else:
   irq='Platform::InterruptId::GfxEop' if op=='EventWriteEop' else 'static_cast<Platform::InterruptId>(queue.pipe_id)'
   body+=' auto signal=[&]{Platform::IrqC::Instance()->Signal('+irq+''');
#ifdef T85_COMPLETION_TEST
 t85_signal(address,bytes);
#endif
 };
'''
   if op=='EventWriteEop':body+=' packet.SignalFence(write,signal);\n'
   else:body+=''' packet.SignalFence(write,signal,[&](VAddr dst,u16 offset,u16 count){
  if(!rasterizer)abort();auto data=rasterizer->ReadCpGds(offset,count);
#ifdef __SWITCH__
  void*target=T8::GuestCast<void*>(dst);
#else
  void*target=reinterpret_cast<void*>(dst);
#endif
  auto*memory=Core::Memory::Instance();size_t size=static_cast<size_t>(count)*4;
  if(size&&!memory->TryWriteBacking(target,data.data(),size))memcpy(target,data.data(),size);
  rasterizer->InvalidateMemory(dst,size);
 });
'''
  body+='''#ifdef T85_COMPLETION_TEST
 t85_completion_written("OP",address,bytes);
#endif
 completion->MarkPublished();
 };
 if(rasterizer)for(;;){
  auto prepared=rasterizer->PublishCpCompletion(address,bytes,publish);
  while(prepared.wait_for(std::chrono::nanoseconds(0))!=std::future_status::ready){YIELD;}
  auto result=prepared.get();if(!result.error)break;if(result.error!=EBUSY)abort();YIELD;
 }else{
  while(!completion->TryEnter()){YIELD;}
  publish();completion->Retire();
 }
 break;}
'''.replace('"OP"','"'+op+'"').replace('YIELD',yld)
  cp=cp[:a]+body+cp[b:];start=a+len(body);count+=1
 assert count in (1,2)
h=(source/'include/video_core/renderer_vulkan/vk_rasterizer.h').read_text()
needle='    void CopyBufferDma(std::shared_ptr<T8::CpDmaWrite> write);';assert needle in h
h='#include "t8_cp_completion.h"\n'+h.replace(needle,needle+'\n    void QueueCpCompletionReady(std::shared_ptr<T8::CpCompletion>);\n    std::future<T8::PauseDownloadResult> PublishCpCompletion(uint64_t,uint32_t,std::function<void()>);\n    std::vector<uint32_t> ReadCpGds(uint32_t,uint32_t);')
rc=(source/'src/video_core/renderer_vulkan/vk_rasterizer.cpp').read_text().replace('#include "video_core/renderer_vulkan/vk_rasterizer.h"','#include "video_core/renderer_vulkan/vk_rasterizer.h"\n#include <vk_mem_alloc.h>')
addition="""
std::vector<uint32_t> Rasterizer::ReadCpGds(uint32_t offset,uint32_t count){
 const auto*buffer=buffer_cache.GetGdsBuffer();const uint64_t bytes=uint64_t(count)*4;
 if(offset>buffer->SizeBytes()||bytes>buffer->SizeBytes()-offset)abort();
 std::vector<uint32_t> data(count);
 if(bytes){if(vmaInvalidateAllocation(buffer->buffer.allocator,buffer->buffer.allocation,offset,bytes)!=VK_SUCCESS)throw std::runtime_error("GDS invalidate failed");memcpy(data.data(),buffer->mapped_data.data()+offset,bytes);}
 return data;
}
void Rasterizer::QueueCpCompletionReady(std::shared_ptr<T8::CpCompletion> completion){
 scheduler.EndRendering();
 const vk::MemoryBarrier2 host_barrier{.srcStageMask=vk::PipelineStageFlagBits2::eAllCommands,.srcAccessMask=vk::AccessFlagBits2::eMemoryWrite,.dstStageMask=vk::PipelineStageFlagBits2::eHost,.dstAccessMask=vk::AccessFlagBits2::eHostRead};
 scheduler.CommandBuffer().pipelineBarrier2(vk::DependencyInfo{.memoryBarrierCount=1,.pMemoryBarriers=&host_barrier});
#ifdef T85_COMPLETION_TEST
 extern void t85_hold_completion(Vulkan::Scheduler&);t85_hold_completion(scheduler);
#endif
 scheduler.DeferPriorityOperation([completion]{completion->MarkReady();});scheduler.Flush();
}
std::future<T8::PauseDownloadResult> Rasterizer::PublishCpCompletion(uint64_t address,uint32_t size,std::function<void()> publish){
 static T8::GenerationDownloadExecutor downloads;
 return downloads.Submit([this,address,size,publish=std::move(publish)](uint64_t generation){
  liverpool->SendCommand<true>([&]{if(size&&IsMapped(address,size))buffer_cache.ReadMemory(address,size,false);T8::GenerationCopyGuard guard(generation);publish();});
 },2000000000ULL);
}
"""
rc=rc.replace('void Rasterizer::CopyBufferDma(',addition+'\nvoid Rasterizer::CopyBufferDma(')
cmd=pm4.read_text();a=cmd.index('struct PM4CmdReleaseMem');a=cmd.index('    void SignalFence(',a);b=end(cmd,a)
method=cmd[a:b].replace('void SignalFence(auto&& signal_irq, auto&& gds_to_mem)','void SignalFence(auto&& write_mem, auto&& signal_irq, auto&& gds_to_mem)')
for old,new in [('*Address<u32*>() = DataDWord();','write_mem(Address<u32*>(),DataDWord(),4);'),('*Address<u64*>() = DataQWord();','write_mem(Address<u64*>(),DataQWord(),8);'),('*Address<u64*>() = GetGpuClock64();','write_mem(Address<u64*>(),GetGpuClock64(),8);'),('*Address<u64*>() = GetGpuPerfCounter();','write_mem(Address<u64*>(),GetGpuPerfCounter(),8);')]:
 assert old in method;method=method.replace(old,new)
cmd=cmd[:a]+method+cmd[b:]
for rel,text in [('src/video_core/amdgpu/liverpool.cpp',cp),('src/video_core/renderer_vulkan/vk_rasterizer.cpp',rc),('include/video_core/renderer_vulkan/vk_rasterizer.h',h),('include/video_core/amdgpu/pm4_cmds.h',cmd)]:
 p=out/rel;p.parent.mkdir(parents=True,exist_ok=True);p.write_text(text)
