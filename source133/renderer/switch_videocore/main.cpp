// SPDX-License-Identifier: GPL-3.0-or-later
// Standalone frozen .me1cap replay. No game CPU/runtime and no consoleInit.
#define u128 nx_u128
#include <switch.h>
#undef u128
#include <array>
#include <cstdlib>
#include <cstdio>
#include <cstring>
#include <filesystem>
#include <fstream>
#include <limits>
#include <span>
#include <string>
#include <vector>
#include <sys/stat.h>
#include <unistd.h>
#include "t8_guest_memory.h"
#include "common/elf_info.h"
#include "common/logging/log.h"
#include "core/memory.h"
#include "core/libraries/gnmdriver/gnmdriver_init.h"
#include "core/libraries/videoout/driver.h"
#include "sdl_window.h"
#include "video_core/amdgpu/liverpool.h"
#include "video_core/renderer_vulkan/vk_instance.h"
#include "video_core/renderer_vulkan/vk_rasterizer.h"
#include "video_core/renderer_vulkan/vk_scheduler.h"
#include "video_core/renderer_vulkan/vk_swapchain.h"
#include <vk_mem_alloc.h>
#include "../replay/pm4_alloc_probe.h"
namespace Me1 {
#include "../replay/capture.h"
}
#include "../replay/work_profile.h"
namespace Digest {
#include "../replay/sha256.h"
}
extern "C" {u32 __nx_applet_type=AppletType_Default;u32 __nx_heap_size=0;}
static void require(bool yes,const char* text){if(!yes)throw std::runtime_error(text);}
static void sync_logs(){std::fflush(nullptr);Common::Log::Flush();if(FILE* f=std::fopen("sdmc:/me1/t8-videocore.log","a")){::fsync(fileno(f));std::fclose(f);}}
static void stage(const char* text){std::printf("T8_STAGE %s\n",text);sync_logs();}
static void dump_capabilities(){
 auto instance=Vulkan::CreateInstance(Frontend::WindowSystemType::Switch,false,false);
 auto [rc,devices]=instance->enumeratePhysicalDevices();require(rc==vk::Result::eSuccess && !devices.empty(),"physical devices unavailable");
 for(auto physical:devices){
  auto properties=physical.getProperties();std::printf("T8_DEVICE %s api=%x vendor=%x device=%x\n",properties.deviceName.data(),properties.apiVersion,properties.vendorID,properties.deviceID);
  auto [status,exts]=physical.enumerateDeviceExtensionProperties();require(status==vk::Result::eSuccess,"device extension query failed");
  for(const auto& e:exts)std::printf("T8_DEVICE_EXTENSION %s %u\n",e.extensionName.data(),e.specVersion);
  const bool robustness=std::any_of(exts.begin(),exts.end(),[](const auto& e){return std::strcmp(e.extensionName.data(),VK_EXT_ROBUSTNESS_2_EXTENSION_NAME)==0;});
  if(robustness){auto chain=physical.getFeatures2<vk::PhysicalDeviceFeatures2,vk::PhysicalDeviceRobustness2FeaturesEXT>();auto features=chain.get<vk::PhysicalDeviceRobustness2FeaturesEXT>();std::printf("T8_ROBUSTNESS2 buffer=%u image=%u nullDescriptor=%u\n",features.robustBufferAccess2,features.robustImageAccess2,features.nullDescriptor);}
  else std::printf("T8_ROBUSTNESS2 extension_absent=1\n");
 }
 sync_logs();
}
static void persist_pixels(VideoCore::Image& image,Vulkan::Scheduler& scheduler){
 require(image.info.num_bits==32 && image.info.num_samples==1,"readback requires 32bit single-sample color");
 require(image.info.pixel_format==vk::Format::eR8G8B8A8Unorm || image.info.pixel_format==vk::Format::eR8G8B8A8Srgb || image.info.pixel_format==vk::Format::eB8G8R8A8Unorm || image.info.pixel_format==vk::Format::eB8G8R8A8Srgb,"RGB byte statistics require RGBA8/BGRA8");
 const u32 width=image.info.size.width,height=image.info.size.height;const size_t bytes=size_t(width)*height*4;
 const VkBufferCreateInfo bi{.sType=VK_STRUCTURE_TYPE_BUFFER_CREATE_INFO,.size=bytes,.usage=VK_BUFFER_USAGE_TRANSFER_DST_BIT,.sharingMode=VK_SHARING_MODE_EXCLUSIVE};
 const VmaAllocationCreateInfo ai{.flags=VMA_ALLOCATION_CREATE_HOST_ACCESS_RANDOM_BIT|VMA_ALLOCATION_CREATE_MAPPED_BIT,.usage=VMA_MEMORY_USAGE_AUTO_PREFER_HOST};
 VkBuffer buffer{};VmaAllocation allocation{};VmaAllocationInfo mapped{};auto allocator=image.instance->GetAllocator();
 require(vmaCreateBuffer(allocator,&bi,&ai,&buffer,&allocation,&mapped)==VK_SUCCESS,"readback allocation failed");
 scheduler.EndRendering();auto cmd=scheduler.CommandBuffer();image.Transit(vk::ImageLayout::eTransferSrcOptimal,vk::AccessFlagBits2::eTransferRead,{},cmd);
 const vk::BufferImageCopy copy{.imageSubresource={vk::ImageAspectFlagBits::eColor,0,0,1},.imageExtent={width,height,1}};
 cmd.copyImageToBuffer(image.GetImage(),vk::ImageLayout::eTransferSrcOptimal,vk::Buffer(buffer),copy);
 const vk::BufferMemoryBarrier2 barrier{.srcStageMask=vk::PipelineStageFlagBits2::eTransfer,.srcAccessMask=vk::AccessFlagBits2::eTransferWrite,.dstStageMask=vk::PipelineStageFlagBits2::eHost,.dstAccessMask=vk::AccessFlagBits2::eHostRead,.buffer=vk::Buffer(buffer),.offset=0,.size=bytes};
 cmd.pipelineBarrier2(vk::DependencyInfo{.bufferMemoryBarrierCount=1,.pBufferMemoryBarriers=&barrier});scheduler.Finish();
 require(vmaInvalidateAllocation(allocator,allocation,0,bytes)==VK_SUCCESS,"readback invalidate failed");
 auto* data=static_cast<const u8*>(mapped.pMappedData);Digest::Sha256 sha(true);sha.update(data,bytes);size_t nonblack=0;
 for(size_t n=0;n<bytes;n+=4)nonblack+=(data[n]||data[n+1]||data[n+2]);
 FILE* report=std::fopen("sdmc:/me1/t8-readback.txt","w");require(report,"cannot write readback report");
 std::fprintf(report,"target=%llx width=%u height=%u format=%d bytes=%zu nonblack_rgb=%zu sha256=%s\n",(unsigned long long)image.info.guest_address,width,height,int(image.info.pixel_format),bytes,nonblack,sha.hexdigest().c_str());
 std::fflush(report);require(::fsync(fileno(report))==0,"cannot sync readback report");std::fclose(report);
 FILE* raw=std::fopen("sdmc:/me1/t8-readback.rgba","wb");require(raw,"cannot write pixels");require(std::fwrite(data,1,bytes,raw)==bytes,"short pixel write");std::fflush(raw);require(::fsync(fileno(raw))==0,"cannot sync pixels");std::fclose(raw);
 std::printf("T8_READBACK bytes=%zu nonblack=%zu sha256=%s\n",bytes,nonblack,sha.hexdigest().c_str());sync_logs();vmaDestroyBuffer(allocator,buffer,allocation);
}
static void present(VideoCore::Image& image,Vulkan::Scheduler& scheduler,Vulkan::Swapchain& swapchain){
 require(swapchain.AcquireNextImage(),"swapchain acquisition failed");scheduler.EndRendering();auto cmd=scheduler.CommandBuffer();
 image.Transit(vk::ImageLayout::eTransferSrcOptimal,vk::AccessFlagBits2::eTransferRead,{},cmd);
 const vk::ImageSubresourceRange range{vk::ImageAspectFlagBits::eColor,0,1,0,1};
 vk::ImageMemoryBarrier2 barrier{.srcStageMask=vk::PipelineStageFlagBits2::eNone,.dstStageMask=vk::PipelineStageFlagBits2::eTransfer,.dstAccessMask=vk::AccessFlagBits2::eTransferWrite,.oldLayout=vk::ImageLayout::eUndefined,.newLayout=vk::ImageLayout::eTransferDstOptimal,.image=swapchain.Image(),.subresourceRange=range};
 cmd.pipelineBarrier2(vk::DependencyInfo{.imageMemoryBarrierCount=1,.pImageMemoryBarriers=&barrier});
 vk::ImageBlit blit{};blit.srcSubresource={vk::ImageAspectFlagBits::eColor,0,0,1};blit.dstSubresource=blit.srcSubresource;
 blit.srcOffsets[1]=vk::Offset3D{int(image.info.size.width),int(image.info.size.height),1};blit.dstOffsets[1]=vk::Offset3D{int(swapchain.GetWidth()),int(swapchain.GetHeight()),1};
 cmd.blitImage(image.GetImage(),vk::ImageLayout::eTransferSrcOptimal,swapchain.Image(),vk::ImageLayout::eTransferDstOptimal,blit,vk::Filter::eNearest);
 barrier.srcStageMask=vk::PipelineStageFlagBits2::eTransfer;barrier.srcAccessMask=vk::AccessFlagBits2::eTransferWrite;barrier.dstStageMask=vk::PipelineStageFlagBits2::eNone;barrier.dstAccessMask={};barrier.oldLayout=vk::ImageLayout::eTransferDstOptimal;barrier.newLayout=vk::ImageLayout::ePresentSrcKHR;
 cmd.pipelineBarrier2(vk::DependencyInfo{.imageMemoryBarrierCount=1,.pImageMemoryBarriers=&barrier});
 Vulkan::SubmitInfo submit{};submit.AddWait(swapchain.GetImageAcquiredSemaphore(),0);submit.AddSignal(swapchain.GetPresentReadySemaphore(),0);scheduler.Flush(submit);scheduler.Finish();{std::scoped_lock lock{Vulkan::Scheduler::submit_mutex};require(swapchain.Present(),"swapchain presentation failed");}
}
int main(int argc,char** argv){
 std::filesystem::create_directories("sdmc:/me1/t8-cache");std::freopen("sdmc:/me1/t8-videocore.log","a",stdout);std::freopen("sdmc:/me1/t8-videocore.log","a",stderr);std::setvbuf(stdout,nullptr,_IONBF,0);std::setvbuf(stderr,nullptr,_IONBF,0);
 try {
  Common::Log::Setup("t8");stage("START no_consoleInit no_explicit_svcSetHeapSize");dump_capabilities();stage("CAPABILITIES_LOGGED");
  const char* path=argc>1?argv[1]:"sdmc:/me1/flip_1686.me1cap";
  if(argc<=1 && !std::filesystem::exists(path))path="sdmc:/me1/flip_2268.me1cap";
  Me1::Capture cap(path);u64 end=0;for(auto r:cap.ranges){require(r.size<=UINT64_MAX-r.guest,"capture range overflow");end=std::max(end,r.guest+r.size);}require(end && end<=0x100000000ULL,"capture exceeds 32bit arena domain");
  const size_t alignment=0x10000;end=(end+alignment-1)&~u64(alignment-1);void* raw=std::malloc(end+alignment);require(raw,"contiguous guest arena allocation failed");T8::guest_base=reinterpret_cast<u8*>((reinterpret_cast<uintptr_t>(raw)+alignment-1)&~(alignment-1));T8::guest_size=end;std::memset(T8::guest_base,0,end);
  for(auto r:cap.ranges)T8::captured.push_back({r.guest,r.guest+r.size});std::sort(T8::captured.begin(),T8::captured.end(),[](auto a,auto b){return a.begin<b.begin;});
  std::vector<T8::Range> merged;for(auto r:T8::captured){if(!merged.empty() && r.begin<=merged.back().end)merged.back().end=std::max(merged.back().end,r.end);else merged.push_back(r);}T8::captured=std::move(merged);
  // Match f952's 64KiB MapMemory rounding and 4MiB managed minimum.
  // Page padding is zero initialized backing; bytes outside mapped regions stay sparse.
  for(auto r:T8::captured){const auto lo=std::max<u64>(Core::MemoryManager::ManagedMinimum,r.begin&~u64(alignment-1)),hi=(r.end+alignment-1)&~u64(alignment-1);if(lo<hi)T8::mapped.push_back({lo,hi});}
  merged.clear();for(auto r:T8::mapped){if(!merged.empty() && r.begin<=merged.back().end)merged.back().end=std::max(merged.back().end,r.end);else merged.push_back(r);}T8::mapped=std::move(merged);
  for(auto r:cap.ranges)for(u64 offset=0;offset<r.size;){const auto n=std::min<u64>(8<<20,r.size-offset);auto data=cap.read(r.guest+offset,n);std::memcpy(T8::GuestToHost(r.guest+offset,n),data.data(),n);offset+=n;}
  std::printf("T8_CAPTURE path=%s bytes=%zu submits=%zu arena=%p size=%llx\n",path,cap.file_size,cap.submits.size(),T8::guest_base,(unsigned long long)end);stage("CAPTURE_LOADED");
  Common::PSFAttributes attributes{};attributes.raw=545259552;Common::ElfInfo::Instance().InitializeForReplay(0x08008011,0x08008000,attributes,"CUSA19500","Mass Effect","01.00");T8::Note("ElfInfo initialized from T5 verified original metadata");
  auto* window=new Frontend::WindowSDL;auto* gpu=new AmdGpu::Liverpool;gpu->ReserveCopyBufferSpace();auto* port=new Libraries::VideoOut::VideoOutPort{};gpu->SetVoPort(port);
  auto* instance=new Vulkan::Instance(*window,0,false,false);auto* scheduler=new Vulkan::Scheduler(*instance);auto* rasterizer=new Vulkan::Rasterizer(*instance,*scheduler,gpu);auto* swapchain=new Vulkan::Swapchain(*instance,*window);
  for(auto r:T8::mapped)rasterizer->MapMemory(r.begin,r.end-r.begin);
  gpu->SubmitGfx(Libraries::GnmDriver::InitSequence350,{});gpu->SubmitDone();gpu->WaitGpuIdle();rasterizer->Finish();stage("INITIALIZED_HW_STATE");
  for(const auto& sub:cap.submits){auto dcb=cap.dwords(sub.dcb,sub.dcb_bytes);auto ccb=sub.ccb_bytes?cap.dwords(sub.ccb,sub.ccb_bytes):std::vector<u32>{};std::printf("T8_SUBMIT dcb=%zu ccb=%zu\n",dcb.size(),ccb.size());gpu->SubmitGfx(dcb,ccb);gpu->SubmitDone();gpu->WaitGpuIdle();rasterizer->Finish();stage("SUBMIT_COMPLETE");}
  const auto& cb=gpu->regs.color_buffers[0];VideoCore::TextureCache::ImageDesc desc(cb,gpu->last_cb_extent[0]);auto& cache=rasterizer->GetTextureCache();auto id=cache.FindImageFromRange(cb.Address(),desc.info.guest_size,false);require(bool(id),"no final draw target in TextureCache");auto& image=cache.GetImage(id);
  persist_pixels(image,*scheduler);stage("READBACK_SAVED");padConfigureInput(1,HidNpadStyleSet_NpadStandard);PadState pad;padInitializeDefault(&pad);
  while(appletMainLoop()){padUpdate(&pad);if(padGetButtonsDown(&pad)&HidNpadButton_Plus)break;present(image,*scheduler,*swapchain);}
  require(instance->GetDevice().waitIdle()==vk::Result::eSuccess,"device idle before exit failed");stage("EXIT_PLUS");std::fflush(nullptr);::_exit(0);
 }catch(const std::exception& e){std::fprintf(stderr,"T8_FAIL %s\n",e.what());sync_logs();::_exit(1);}
}
