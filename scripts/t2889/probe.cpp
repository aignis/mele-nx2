// Standalone diagnostic only: no game code, assets, guest CPU or gameplay FPS.
// Reuses NebadasSwifty's ReXGlue/Xenia clock, fiber and Xenos opcode sources.
#include <switch.h>
#include <vulkan/vulkan.h>
#include <rex/thread/fiber.h>
#include <rex/thread/mutex.h>
#include <rex/chrono/clock.h>
#include <rex/graphics/format/ucode.h>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <thread>
#include <stdexcept>

static FILE* log_file;
static void log(const char* text) {
  printf("%s\n", text);
  if (log_file) { fprintf(log_file, "%s\n", text); fflush(log_file); }
  consoleUpdate(nullptr);
}
static void require(bool ok, const char* why) { if (!ok) throw std::runtime_error(why); }
static void vkcheck(VkResult result, const char* op) {
  if (result != VK_SUCCESS) {
    char buf[180]; snprintf(buf, sizeof(buf), "%s VkResult=%d", op, result);
    throw std::runtime_error(buf);
  }
}
struct FiberTest { rex::thread::Fiber* caller; unsigned visits = 0; };
static void fiber_entry(void* arg) {
  auto* s = static_cast<FiberTest*>(arg);
  for (;;) { ++s->visits; rex::thread::Fiber::SwitchTo(s->caller); }
}
static void runtime_test() {
  auto lock = rex::thread::global_critical_region::AcquireDirect();
  FiberTest s{rex::thread::Fiber::ConvertCurrentThread()};
  auto* child = rex::thread::Fiber::Create(128 * 1024, fiber_entry, &s);
  require(child != nullptr, "Fiber::Create");
  for (unsigned i = 1; i <= 1000; ++i) {
    rex::thread::Fiber::SwitchTo(child);
    require(s.visits == i && rex::thread::Fiber::Current() == s.caller, "fiber resume invariant");
  }
  child->Destroy();
  s.caller->Destroy();
}
static uint32_t memory_type(VkPhysicalDevice gpu, uint32_t mask, VkMemoryPropertyFlags flags) {
  VkPhysicalDeviceMemoryProperties m{}; vkGetPhysicalDeviceMemoryProperties(gpu, &m);
  for (uint32_t i = 0; i < m.memoryTypeCount; ++i)
    if ((mask & (1u << i)) && (m.memoryTypes[i].propertyFlags & flags) == flags) return i;
  throw std::runtime_error("No compatible Vulkan memory type");
}
static void renderer_probe() {
  VkApplicationInfo ai{VK_STRUCTURE_TYPE_APPLICATION_INFO};
  ai.pApplicationName = "T2889 isolated backend"; ai.apiVersion = VK_API_VERSION_1_1;
  VkInstanceCreateInfo ici{VK_STRUCTURE_TYPE_INSTANCE_CREATE_INFO}; ici.pApplicationInfo = &ai;
  VkInstance instance; vkcheck(vkCreateInstance(&ici, nullptr, &instance), "vkCreateInstance");
  uint32_t count = 0; vkcheck(vkEnumeratePhysicalDevices(instance, &count, nullptr), "enumerate");
  require(count > 0, "No physical device");
  VkPhysicalDevice gpu; count = 1;
  VkResult en = vkEnumeratePhysicalDevices(instance, &count, &gpu);
  require(en == VK_SUCCESS || en == VK_INCOMPLETE, "enumerate device");
  VkPhysicalDeviceProperties props{}; vkGetPhysicalDeviceProperties(gpu, &props);
  char message[256]; snprintf(message, sizeof(message), "GPU=%s api=%u driver=%u", props.deviceName, props.apiVersion, props.driverVersion); log(message);
  uint32_t qc = 0; vkGetPhysicalDeviceQueueFamilyProperties(gpu, &qc, nullptr);
  auto* qprops = new VkQueueFamilyProperties[qc]; vkGetPhysicalDeviceQueueFamilyProperties(gpu, &qc, qprops);
  uint32_t family = qc;
  for (uint32_t i = 0; i < qc; ++i) if (qprops[i].queueFlags & VK_QUEUE_GRAPHICS_BIT) { family = i; break; }
  delete[] qprops; require(family < qc, "No graphics queue");
  float priority = 1;
  VkDeviceQueueCreateInfo qi{VK_STRUCTURE_TYPE_DEVICE_QUEUE_CREATE_INFO}; qi.queueFamilyIndex = family; qi.queueCount = 1; qi.pQueuePriorities = &priority;
  VkDeviceCreateInfo dci{VK_STRUCTURE_TYPE_DEVICE_CREATE_INFO}; dci.queueCreateInfoCount = 1; dci.pQueueCreateInfos = &qi;
  VkDevice dev; vkcheck(vkCreateDevice(gpu, &dci, nullptr, &dev), "vkCreateDevice");
  VkQueue queue; vkGetDeviceQueue(dev, family, 0, &queue);
  VkImageCreateInfo im{VK_STRUCTURE_TYPE_IMAGE_CREATE_INFO}; im.imageType = VK_IMAGE_TYPE_2D; im.format = VK_FORMAT_R8G8B8A8_UNORM;
  im.extent = {960,544,1}; im.mipLevels = im.arrayLayers = 1; im.samples = VK_SAMPLE_COUNT_1_BIT; im.tiling = VK_IMAGE_TILING_OPTIMAL;
  im.usage = VK_IMAGE_USAGE_TRANSFER_DST_BIT | VK_IMAGE_USAGE_TRANSFER_SRC_BIT;
  VkImage image; vkcheck(vkCreateImage(dev, &im, nullptr, &image), "image");
  VkMemoryRequirements mr{}; vkGetImageMemoryRequirements(dev, image, &mr);
  VkMemoryAllocateInfo alloc{VK_STRUCTURE_TYPE_MEMORY_ALLOCATE_INFO}; alloc.allocationSize = mr.size; alloc.memoryTypeIndex = memory_type(gpu, mr.memoryTypeBits, VK_MEMORY_PROPERTY_DEVICE_LOCAL_BIT);
  VkDeviceMemory image_mem; vkcheck(vkAllocateMemory(dev, &alloc, nullptr, &image_mem), "image memory"); vkcheck(vkBindImageMemory(dev, image, image_mem, 0), "bind image");
  VkBufferCreateInfo bi{VK_STRUCTURE_TYPE_BUFFER_CREATE_INFO}; bi.size = 960 * 544 * 4; bi.usage = VK_BUFFER_USAGE_TRANSFER_DST_BIT;
  VkBuffer buffer; vkcheck(vkCreateBuffer(dev, &bi, nullptr, &buffer), "buffer");
  vkGetBufferMemoryRequirements(dev, buffer, &mr); alloc.allocationSize = mr.size;
  alloc.memoryTypeIndex = memory_type(gpu, mr.memoryTypeBits, VK_MEMORY_PROPERTY_HOST_VISIBLE_BIT | VK_MEMORY_PROPERTY_HOST_COHERENT_BIT);
  VkDeviceMemory buffer_mem; vkcheck(vkAllocateMemory(dev, &alloc, nullptr, &buffer_mem), "buffer memory"); vkcheck(vkBindBufferMemory(dev, buffer, buffer_mem, 0), "bind buffer");
  VkCommandPoolCreateInfo pi{VK_STRUCTURE_TYPE_COMMAND_POOL_CREATE_INFO}; pi.queueFamilyIndex = family;
  VkCommandPool pool; vkcheck(vkCreateCommandPool(dev, &pi, nullptr, &pool), "pool");
  VkCommandBufferAllocateInfo cai{VK_STRUCTURE_TYPE_COMMAND_BUFFER_ALLOCATE_INFO}; cai.commandPool = pool; cai.level = VK_COMMAND_BUFFER_LEVEL_PRIMARY; cai.commandBufferCount = 1;
  VkCommandBuffer cb; vkcheck(vkAllocateCommandBuffers(dev, &cai, &cb), "command buffer");
  VkCommandBufferBeginInfo begin{VK_STRUCTURE_TYPE_COMMAND_BUFFER_BEGIN_INFO}; vkcheck(vkBeginCommandBuffer(cb, &begin), "begin");
  VkImageMemoryBarrier barrier{VK_STRUCTURE_TYPE_IMAGE_MEMORY_BARRIER}; barrier.image = image; barrier.oldLayout = VK_IMAGE_LAYOUT_UNDEFINED; barrier.newLayout = VK_IMAGE_LAYOUT_TRANSFER_DST_OPTIMAL;
  barrier.srcQueueFamilyIndex = barrier.dstQueueFamilyIndex = VK_QUEUE_FAMILY_IGNORED;
  barrier.subresourceRange = {VK_IMAGE_ASPECT_COLOR_BIT,0,1,0,1}; barrier.dstAccessMask = VK_ACCESS_TRANSFER_WRITE_BIT;
  vkCmdPipelineBarrier(cb, VK_PIPELINE_STAGE_TOP_OF_PIPE_BIT, VK_PIPELINE_STAGE_TRANSFER_BIT, 0, 0,nullptr,0,nullptr,1,&barrier);
  VkClearColorValue color{}; color.float32[0] = color.float32[3] = 1;
  vkCmdClearColorImage(cb, image, VK_IMAGE_LAYOUT_TRANSFER_DST_OPTIMAL, &color, 1, &barrier.subresourceRange);
  barrier.oldLayout = VK_IMAGE_LAYOUT_TRANSFER_DST_OPTIMAL; barrier.newLayout = VK_IMAGE_LAYOUT_TRANSFER_SRC_OPTIMAL;
  barrier.srcAccessMask = VK_ACCESS_TRANSFER_WRITE_BIT; barrier.dstAccessMask = VK_ACCESS_TRANSFER_READ_BIT;
  vkCmdPipelineBarrier(cb,VK_PIPELINE_STAGE_TRANSFER_BIT,VK_PIPELINE_STAGE_TRANSFER_BIT,0,0,nullptr,0,nullptr,1,&barrier);
  VkBufferImageCopy copy{}; copy.imageSubresource = {VK_IMAGE_ASPECT_COLOR_BIT,0,0,1}; copy.imageExtent = im.extent;
  vkCmdCopyImageToBuffer(cb,image,VK_IMAGE_LAYOUT_TRANSFER_SRC_OPTIMAL,buffer,1,&copy);
  VkMemoryBarrier host{VK_STRUCTURE_TYPE_MEMORY_BARRIER}; host.srcAccessMask = VK_ACCESS_TRANSFER_WRITE_BIT; host.dstAccessMask = VK_ACCESS_HOST_READ_BIT;
  vkCmdPipelineBarrier(cb,VK_PIPELINE_STAGE_TRANSFER_BIT,VK_PIPELINE_STAGE_HOST_BIT,0,1,&host,0,nullptr,0,nullptr);
  vkcheck(vkEndCommandBuffer(cb), "end");
  VkFenceCreateInfo fi{VK_STRUCTURE_TYPE_FENCE_CREATE_INFO}; VkFence fence; vkcheck(vkCreateFence(dev,&fi,nullptr,&fence),"fence");
  VkSubmitInfo submit{VK_STRUCTURE_TYPE_SUBMIT_INFO}; submit.commandBufferCount = 1; submit.pCommandBuffers = &cb;
  vkcheck(vkQueueSubmit(queue,1,&submit,fence),"submit"); vkcheck(vkWaitForFences(dev,1,&fence,VK_TRUE,10000000000ull),"wait bounded 10s");
  void* bytes; vkcheck(vkMapMemory(dev,buffer_mem,0,bi.size,0,&bytes),"map");
  const auto* pixels = static_cast<const unsigned char*>(bytes);
  for (size_t i=0; i<bi.size; i+=4) require(pixels[i]==255 && pixels[i+1]==0 && pixels[i+2]==0 && pixels[i+3]==255,"960x544 readback mismatch");
  vkUnmapMemory(dev,buffer_mem); vkDestroyFence(dev,fence,nullptr); vkDestroyCommandPool(dev,pool,nullptr);
  vkDestroyBuffer(dev,buffer,nullptr); vkFreeMemory(dev,buffer_mem,nullptr); vkDestroyImage(dev,image,nullptr); vkFreeMemory(dev,image_mem,nullptr);
  vkDestroyDevice(dev,nullptr); vkDestroyInstance(instance,nullptr);
  log("PASS Vulkan offscreen clear/readback 960x544; NOT game renderer or scene FPS");
}
int main() {
  consoleInit(nullptr);
  log_file = fopen("sdmc:/switch/t2889-probe.log", "w");
  PadState pad; padConfigureInput(1,HidNpadStyleSet_NpadStandard); padInitializeDefault(&pad);
  log("T2889 START: standalone runtime/backend; no game data; press + after result");
  int status = 1;
  try {
    runtime_test(); std::exception_ptr error;
    std::thread other([&]{try {runtime_test();} catch (...) {error=std::current_exception();}}); other.join();
    if (error) std::rethrow_exception(error);
    require(rex::chrono::Clock::host_tick_frequency_platform() > 0, "tick frequency");
    auto before = rex::chrono::Clock::host_tick_count_platform(); svcSleepThread(1000000);
    require(rex::chrono::Clock::host_tick_count_platform() > before,"tick monotonicity");
    require(!strcmp(rex::graphics::ucode::kAluScalarOpcodeInfos[0].name,"adds"),"Xenos opcode metadata");
    log("PASS upstream fibers 1000 switches x 2 threads, clock, Xenos ALU metadata");
    renderer_probe(); status = 0; log("PASS T2889 standalone; full game NOT tested");
  } catch (const std::exception& e) { log(e.what()); log("FAIL T2889"); }
  while (appletMainLoop()) { padUpdate(&pad); if (padGetButtonsDown(&pad)&HidNpadButton_Plus) break; consoleUpdate(nullptr); svcSleepThread(16000000); }
  if (log_file) fclose(log_file); consoleExit(nullptr); return status;
}
