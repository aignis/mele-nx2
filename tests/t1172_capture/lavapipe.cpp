// Extension of T1076's real-Vulkan harness, not a replay of the incident.
#include "video_core/renderer_vulkan/vk_instance.h"
#include "video_core/renderer_vulkan/vk_scheduler.h"
#include "t351_host_import.h"
#include "t1172_capture.h"
#include <dlfcn.h>
#include <cassert>
#include <cerrno>
#include <sys/stat.h>
#include <stdexcept>
VULKAN_HPP_DEFAULT_DISPATCH_LOADER_DYNAMIC_STORAGE
namespace Vulkan {vk::Result T1141WaitTimeline(vk::Device,vk::Semaphore,u64,u64);}
static std::string mode,root;static bool capture_io;static unsigned submits,dispatches,reads,invalidates;
extern "C" void test_sinks(int,int);
extern "C" int lift_session_fatal_write(const char*,unsigned long);
extern "C" void t33_submit(uint64_t,unsigned){++submits;}
extern "C" void t33_fatal(const char*,int32_t){throw std::runtime_error("fatal");}
extern "C" int t272_mark(const char*,const char*,uintptr_t,int32_t,uint64_t,uintptr_t){return 0;}
namespace Common {void SetCurrentThreadName(const char*){}}
namespace T1059 {bool FailPersist(const std::string& n){return capture_io && mode=="marker" && n=="complete";}}
extern "C" ssize_t __real_write(int,const void*,size_t);
extern "C" int __real_fsync(int);
extern "C" int __real_close(int);
extern "C" ssize_t __wrap_write(int f,const void* p,size_t n){if(capture_io && mode=="write"){errno=ENOSPC;return -1;}return __real_write(f,p,n);}
extern "C" int __wrap_fsync(int f){if(capture_io && mode=="fsync"){errno=EIO;return -1;}return __real_fsync(f);}
extern "C" int __wrap_close(int f){return __real_close(f);}
static void Event(const char* n,uint64_t a=0,uint64_t b=0){T1172::Observe(n,a,b);}
// Observe effective Vulkan calls, forwarding to lavapipe. Faults are explicit test injections.
static std::ofstream commands;
static PFN_vkCmdPipelineBarrier2 real_barrier;
static PFN_vkCmdDispatch real_dispatch;
static PFN_vkInvalidateMappedMemoryRanges real_invalidate;
static PFN_vkQueueSubmit real_submit;
static unsigned api_invalidates,api_submits;
static PFN_vkCmdUpdateBuffer real_update;
static PFN_vkCmdPushConstants real_push;
static PFN_vkCmdBindDescriptorSets real_sets;
static PFN_vkCmdBindPipeline real_bind;
static VKAPI_ATTR void VKAPI_CALL Update(VkCommandBuffer cb,VkBuffer buffer,VkDeviceSize offset,VkDeviceSize size,const void* data){commands<<"vkCmdUpdateBuffer cb="<<(uint64_t)cb<<" buffer="<<(uint64_t)buffer<<" offset="<<offset<<" bytes="<<size<<" sha1="<<T1059::Hash(data,size)<<"\n";real_update(cb,buffer,offset,size,data);}
static VKAPI_ATTR void VKAPI_CALL Push(VkCommandBuffer cb,VkPipelineLayout layout,VkShaderStageFlags stages,uint32_t offset,uint32_t size,const void* data){commands<<"vkCmdPushConstants cb="<<(uint64_t)cb<<" layout="<<(uint64_t)layout<<" stages="<<stages<<" offset="<<offset<<" bytes="<<size<<" sha1="<<T1059::Hash(data,size)<<"\n";real_push(cb,layout,stages,offset,size,data);}
static VKAPI_ATTR void VKAPI_CALL Sets(VkCommandBuffer cb,VkPipelineBindPoint point,VkPipelineLayout layout,uint32_t first,uint32_t count,const VkDescriptorSet* sets,uint32_t dyn_count,const uint32_t* dyn){commands<<"vkCmdBindDescriptorSets cb="<<(uint64_t)cb<<" point="<<int(point)<<" layout="<<(uint64_t)layout<<" first="<<first<<" count="<<count<<" dynamic="<<dyn_count<<"\n";for(unsigned i=0;i<count;++i)commands<<"set "<<(uint64_t)sets[i]<<"\n";real_sets(cb,point,layout,first,count,sets,dyn_count,dyn);}
static VKAPI_ATTR void VKAPI_CALL Bind(VkCommandBuffer cb,VkPipelineBindPoint point,VkPipeline pipeline){commands<<"vkCmdBindPipeline cb="<<(uint64_t)cb<<" point="<<int(point)<<" pipeline="<<(uint64_t)pipeline<<"\n";real_bind(cb,point,pipeline);}

static VKAPI_ATTR void VKAPI_CALL Barrier(VkCommandBuffer cb,const VkDependencyInfo* dep){
 commands<<"vkCmdPipelineBarrier2 cb="<<(uint64_t)cb<<" memory="<<dep->memoryBarrierCount<<" buffers="<<dep->bufferMemoryBarrierCount<<" images="<<dep->imageMemoryBarrierCount<<"\n";
 for(unsigned i=0;i<dep->memoryBarrierCount;++i){auto b=dep->pMemoryBarriers[i];commands<<"memory "<<b.srcStageMask<<" "<<b.srcAccessMask<<" "<<b.dstStageMask<<" "<<b.dstAccessMask<<"\n";}
 real_barrier(cb,dep);
}
static VKAPI_ATTR void VKAPI_CALL Dispatch(VkCommandBuffer cb,uint32_t x,uint32_t y,uint32_t z){++dispatches;commands<<"vkCmdDispatch cb="<<(uint64_t)cb<<" groups="<<x<<","<<y<<","<<z<<"\n";real_dispatch(cb,x,y,z);}
static VKAPI_ATTR VkResult VKAPI_CALL Invalidate(VkDevice dev,uint32_t n,const VkMappedMemoryRange* ranges){
 ++api_invalidates;bool inject=mode=="invalidate" && api_invalidates==2;
 auto rc=inject?VK_ERROR_MEMORY_MAP_FAILED:real_invalidate(dev,n,ranges);
 commands<<"vkInvalidateMappedMemoryRanges count="<<n<<" result="<<int(rc)<<" injected="<<inject<<"\n";
 for(unsigned i=0;i<n;++i)commands<<"range "<<(uint64_t)ranges[i].memory<<" "<<ranges[i].offset<<" "<<ranges[i].size<<"\n";
 return rc;
}
static VKAPI_ATTR VkResult VKAPI_CALL Submit(VkQueue q,uint32_t n,const VkSubmitInfo* info,VkFence fence){
 ++api_submits;auto rc=real_submit(q,n,info,fence);commands<<"vkQueueSubmit count="<<n<<" result="<<int(rc)<<"\n";
 for(unsigned i=0;i<n;++i){auto t=(const VkTimelineSemaphoreSubmitInfo*)info[i].pNext;assert(t && t->sType==VK_STRUCTURE_TYPE_TIMELINE_SEMAPHORE_SUBMIT_INFO);for(unsigned j=0;j<t->signalSemaphoreValueCount;++j)commands<<"signal "<<(uint64_t)info[i].pSignalSemaphores[j]<<" "<<t->pSignalSemaphoreValues[j]<<"\n";}
 return rc;
}

template<class T> static void Save(const std::string& n,const T* data,size_t bytes){std::ofstream f(root+"/"+n,std::ios::binary);f.write((const char*)data,bytes);assert(f.good());}
#define OK(x) assert((x)==VK_SUCCESS)
int main(int argc,char** argv){
 assert(argc==4);root=argv[1];mode=argv[2];
 int log=open((root+"/cpu.log").c_str(),O_WRONLY|O_CREAT|O_EXCL,0600);assert(log>=0);test_sinks(log,-1);
 const std::string label="SYNTHETIC-GPU-build SYNTHETIC-GPU-run; not incident inputs\n";
 assert(lift_session_fatal_write(label.data(),label.size()));T1172::journal=lift_session_fatal_write;
 auto lib=dlopen("libvulkan.so.1",RTLD_NOW);assert(lib);auto gp=(PFN_vkGetInstanceProcAddr)dlsym(lib,"vkGetInstanceProcAddr");assert(gp);
 auto& v=VULKAN_HPP_DEFAULT_DISPATCHER;v.init(gp);
 VkApplicationInfo app{VK_STRUCTURE_TYPE_APPLICATION_INFO};app.pApplicationName="T1076 extended T1172";app.apiVersion=VK_API_VERSION_1_3;
 VkInstanceCreateInfo ic{VK_STRUCTURE_TYPE_INSTANCE_CREATE_INFO};ic.pApplicationInfo=&app;VkInstance inst;OK(v.vkCreateInstance(&ic,nullptr,&inst));v.init(vk::Instance(inst));
 uint32_t count=0;OK(v.vkEnumeratePhysicalDevices(inst,&count,nullptr));std::vector<VkPhysicalDevice> devices(count);OK(v.vkEnumeratePhysicalDevices(inst,&count,devices.data()));assert(count);
 VkPhysicalDevice phys=devices[0];VkPhysicalDeviceProperties prop{};v.vkGetPhysicalDeviceProperties(phys,&prop);assert(std::string(prop.deviceName).find("llvmpipe")!=std::string::npos);
 v.vkGetPhysicalDeviceQueueFamilyProperties(phys,&count,nullptr);std::vector<VkQueueFamilyProperties> fam(count);v.vkGetPhysicalDeviceQueueFamilyProperties(phys,&count,fam.data());uint32_t qi=0;while(!(fam[qi].queueFlags&VK_QUEUE_COMPUTE_BIT))++qi;
 // Enable supported shader capabilities of the unmodified candidate SPIR-V.
 VkPhysicalDeviceVulkan13Features f13{VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_VULKAN_1_3_FEATURES};
 VkPhysicalDeviceVulkan12Features f12{VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_VULKAN_1_2_FEATURES,&f13};
 VkPhysicalDeviceVulkan11Features f11{VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_VULKAN_1_1_FEATURES,&f12};
 VkPhysicalDeviceFeatures2 features{VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_FEATURES_2,&f11};v.vkGetPhysicalDeviceFeatures2(phys,&features);
 assert(f12.timelineSemaphore && f12.bufferDeviceAddress && f13.synchronization2);
 float priority=1;VkDeviceQueueCreateInfo qc{VK_STRUCTURE_TYPE_DEVICE_QUEUE_CREATE_INFO};qc.queueFamilyIndex=qi;qc.queueCount=1;qc.pQueuePriorities=&priority;
 const char* exts[]={VK_EXT_EXTERNAL_MEMORY_HOST_EXTENSION_NAME};VkDeviceCreateInfo dc{VK_STRUCTURE_TYPE_DEVICE_CREATE_INFO,&features};dc.queueCreateInfoCount=1;dc.pQueueCreateInfos=&qc;dc.enabledExtensionCount=1;dc.ppEnabledExtensionNames=exts;
 VkDevice dev;OK(v.vkCreateDevice(phys,&dc,nullptr,&dev));v.init(vk::Device(dev));VkQueue queue;v.vkGetDeviceQueue(dev,qi,0,&queue);
 commands.open(root+"/effective-commands.txt");commands<<"SYNTHETIC harness, Vulkan API stream; not native GPU command bytes or incident replay\n";
 real_update=v.vkCmdUpdateBuffer;v.vkCmdUpdateBuffer=Update;
 real_push=v.vkCmdPushConstants;v.vkCmdPushConstants=Push;
 real_sets=v.vkCmdBindDescriptorSets;v.vkCmdBindDescriptorSets=Sets;
 real_bind=v.vkCmdBindPipeline;v.vkCmdBindPipeline=Bind;
 real_barrier=v.vkCmdPipelineBarrier2;v.vkCmdPipelineBarrier2=Barrier;
 real_dispatch=v.vkCmdDispatch;v.vkCmdDispatch=Dispatch;
 real_invalidate=v.vkInvalidateMappedMemoryRanges;v.vkInvalidateMappedMemoryRanges=Invalidate;
 real_submit=v.vkQueueSubmit;v.vkQueueSubmit=Submit;
 size_t arena_size=4*1024*1024;void* host=std::aligned_alloc(65536,arena_size);assert(host);memset(host,0xa5,arena_size);
 assert(T351::Create(phys,dev,host,arena_size,VK_BUFFER_USAGE_STORAGE_BUFFER_BIT|VK_BUFFER_USAGE_SHADER_DEVICE_ADDRESS_BIT|VK_BUFFER_USAGE_TRANSFER_DST_BIT));
 assert(T351::capture_map);T351::enabled=true;
 // Import helper selects HOST_COHERENT if available; invalidate is still a real Vulkan call.
 std::ofstream(root+"/device.txt")<<"SYNTHETIC data only\n"<<prop.deviceName<<"\napi "<<prop.apiVersion<<" driver "<<prop.driverVersion<<"\n";
 std::ifstream file(argv[3],std::ios::binary);std::vector<unsigned char> spv((std::istreambuf_iterator<char>(file)),{});
 assert(T1059::Hash(spv.data(),spv.size())=="8390449bea82cfc3642117f87ac4077549802ac4");
 VkShaderModuleCreateInfo mc{VK_STRUCTURE_TYPE_SHADER_MODULE_CREATE_INFO};mc.codeSize=spv.size();mc.pCode=(const uint32_t*)spv.data();VkShaderModule module;OK(v.vkCreateShaderModule(dev,&mc,nullptr,&module));
 VkDescriptorSetLayoutBinding bindings[3]{};for(unsigned i=0;i<3;++i)bindings[i]={i,VK_DESCRIPTOR_TYPE_STORAGE_BUFFER,1,VK_SHADER_STAGE_COMPUTE_BIT,nullptr};
 VkDescriptorSetLayoutCreateInfo lc{VK_STRUCTURE_TYPE_DESCRIPTOR_SET_LAYOUT_CREATE_INFO};lc.bindingCount=3;lc.pBindings=bindings;VkDescriptorSetLayout layout;OK(v.vkCreateDescriptorSetLayout(dev,&lc,nullptr,&layout));
 VkPushConstantRange pc{VK_SHADER_STAGE_COMPUTE_BIT,0,128};VkPipelineLayoutCreateInfo plc{VK_STRUCTURE_TYPE_PIPELINE_LAYOUT_CREATE_INFO};plc.setLayoutCount=1;plc.pSetLayouts=&layout;plc.pushConstantRangeCount=1;plc.pPushConstantRanges=&pc;VkPipelineLayout pl;OK(v.vkCreatePipelineLayout(dev,&plc,nullptr,&pl));
 VkComputePipelineCreateInfo pci{VK_STRUCTURE_TYPE_COMPUTE_PIPELINE_CREATE_INFO};pci.stage={VK_STRUCTURE_TYPE_PIPELINE_SHADER_STAGE_CREATE_INFO,nullptr,0,VK_SHADER_STAGE_COMPUTE_BIT,module,"main",nullptr};pci.layout=pl;VkPipeline pipe;OK(v.vkCreateComputePipelines(dev,VK_NULL_HANDLE,1,&pci,nullptr,&pipe));
 commands<<"created_compute_pipeline pipeline="<<(uint64_t)pipe<<" module="<<(uint64_t)module<<" entry=main layout="<<(uint64_t)pl<<" spirv_sha1="<<T1059::Hash(spv.data(),spv.size())<<"\n";
 VkDescriptorPoolSize size{VK_DESCRIPTOR_TYPE_STORAGE_BUFFER,3};VkDescriptorPoolCreateInfo poolci{VK_STRUCTURE_TYPE_DESCRIPTOR_POOL_CREATE_INFO};poolci.maxSets=1;poolci.poolSizeCount=1;poolci.pPoolSizes=&size;VkDescriptorPool pool;OK(v.vkCreateDescriptorPool(dev,&poolci,nullptr,&pool));
 VkDescriptorSetAllocateInfo da{VK_STRUCTURE_TYPE_DESCRIPTOR_SET_ALLOCATE_INFO,nullptr,pool,1,&layout};VkDescriptorSet set;OK(v.vkAllocateDescriptorSets(dev,&da,&set));
 const uint64_t offsets[]={0,4096,8192};VkDescriptorBufferInfo infos[3]{};VkWriteDescriptorSet ws[3]{};
 for(unsigned i=0;i<3;++i){infos[i]={T351::imported.buffer,offsets[i],1024};ws[i]={VK_STRUCTURE_TYPE_WRITE_DESCRIPTOR_SET,nullptr,set,i,0,1,VK_DESCRIPTOR_TYPE_STORAGE_BUFFER,nullptr,&infos[i],nullptr};}v.vkUpdateDescriptorSets(dev,3,ws,0,nullptr);
 for(unsigned i=0;i<3;++i)commands<<"vkUpdateDescriptorSets set="<<(uint64_t)set<<" binding="<<i<<" type="<<int(ws[i].descriptorType)<<" buffer="<<(uint64_t)infos[i].buffer<<" offset="<<infos[i].offset<<" range="<<infos[i].range<<"\n";
 uint32_t control[256]{},source[256],initial[256];control[0]=mode=="tail"?7:mode=="max"?UINT32_MAX:255;
 for(unsigned i=0;i<256;++i){source[i]=0x3f000000u+i*997;initial[i]=0xdead0000u+i;}
 uint32_t push[32]{};push[4]=256; // Candidate's packed ud_6 lives at byte 16.
 T1172::Snapshot snap;snap.ordinal=9472;snap.program=0xd0b46c74;snap.key=0; // synthetic pipeline, no incident key claim
 snap.variant=0;snap.module=(uint64_t)module;snap.spv=spv;snap.cpu_base=(uint64_t)T351::capture_map;snap.ud6=256;snap.groups[0]=4;snap.groups[1]=snap.groups[2]=1;
 snap.push.assign((unsigned char*)push,(unsigned char*)push+sizeof push);
 const std::string synthetic="SYNTHETIC harness registers/profile; GPU/device in device.txt";snap.regs.assign(synthetic.begin(),synthetic.end());snap.profile=snap.regs;
 for(unsigned i=0;i<3;++i)snap.bindings.push_back({(uint64_t)T351::imported.buffer,offsets[i],1024,i,0,VK_DESCRIPTOR_TYPE_STORAGE_BUFFER});
 bool accepted=false,failed=false;unsigned callbacks=0;std::vector<std::vector<unsigned char>> bytes;
 {
 Vulkan::Instance instance{vk::PhysicalDevice(phys),vk::Device(dev),vk::Queue(queue),qi};Vulkan::Scheduler scheduler(instance);
 T1172::observing=true;
 auto drain=[&](T1141::Phase phase){T1141::Drain(9472,phase,lift_session_fatal_write,[&]{Vulkan::SubmitInfo info{};scheduler.Flush(info);return info.signal_ticks[0];},[&](uint64_t tick){auto rc=Vulkan::T1141WaitTimeline(vk::Device(dev),scheduler.GetMasterSemaphore()->Handle(),tick,UINT64_MAX);return mode=="wait" && phase==T1141::Preparation?-4:int32_t(rc);},[](const char*,int32_t){throw std::runtime_error("drain rejected");});};
 drain(T1141::Previous);
 auto cb=scheduler.CommandBuffer();
 Event("vkCmdUpdateBuffer_control",0,sizeof control);v.vkCmdUpdateBuffer(VkCommandBuffer(cb),T351::imported.buffer,offsets[0],sizeof control,control);
 Event("vkCmdUpdateBuffer_source",4096,sizeof source);v.vkCmdUpdateBuffer(VkCommandBuffer(cb),T351::imported.buffer,offsets[1],sizeof source,source);
 Event("vkCmdUpdateBuffer_destination",8192,sizeof initial);v.vkCmdUpdateBuffer(VkCommandBuffer(cb),T351::imported.buffer,offsets[2],sizeof initial,initial);
 scheduler.DeferOperation([&]{++callbacks;});
 vk::MemoryBarrier2 hostbar{.srcStageMask=vk::PipelineStageFlagBits2::eAllCommands,.srcAccessMask=vk::AccessFlagBits2::eMemoryWrite,.dstStageMask=vk::PipelineStageFlagBits2::eHost,.dstAccessMask=vk::AccessFlagBits2::eHostRead};
 vk::DependencyInfo dep{.memoryBarrierCount=1,.pMemoryBarriers=&hostbar};cb.pipelineBarrier2(dep);Event("gpu_to_host_barrier");
 try {
  if(mode=="journal")test_sinks(-1,-1);
  drain(T1141::Preparation);snap.tick=T1141::success_tick;
  if(mode=="unconfirmed")T1141::durable_success=0;
  if(mode=="bounds")snap.bindings[2].offset=arena_size;
  bool ok=T1172::ReadInputs(snap,T351::imported.size,[&](uint64_t a,uint64_t n){++invalidates;bool rc=T351::Sync(a,n,false);Event("invalidate",a,rc);return rc;},[&](uint64_t a,void* p,size_t n){++reads;if(mode=="read")return false;memcpy(p,(unsigned char*)T351::capture_map+a,n);return true;},bytes);
  if(!ok)throw std::runtime_error("read rejected");
  assert(bytes[0].size()==4 && !memcmp(bytes[0].data(),control,4));assert(!memcmp(bytes[1].data(),source,bytes[1].size()));assert(!memcmp(bytes[2].data(),initial,sizeof initial));
  capture_io=true;ok=T1172::Persist(root,"SYNTHETIC-GPU-build","SYNTHETIC-GPU-run",snap,bytes);capture_io=false;if(!ok)throw std::runtime_error("persist rejected");
  Event("inputs_durable",9472,snap.tick);accepted=true;
  // Preparation visibility to the shader, separate from HOST_READ visibility.
  cb=scheduler.CommandBuffer();vk::MemoryBarrier2 shaderbar{.srcStageMask=vk::PipelineStageFlagBits2::eAllCommands,.srcAccessMask=vk::AccessFlagBits2::eMemoryWrite,.dstStageMask=vk::PipelineStageFlagBits2::eComputeShader,.dstAccessMask=vk::AccessFlagBits2::eShaderRead|vk::AccessFlagBits2::eShaderWrite};
  dep.pMemoryBarriers=&shaderbar;cb.pipelineBarrier2(dep);Event("descriptor_barriers");
  v.vkCmdPushConstants(VkCommandBuffer(cb),pl,VK_SHADER_STAGE_COMPUTE_BIT,0,sizeof push,push);Event("push_constants",0,sizeof push);
  v.vkCmdBindDescriptorSets(VkCommandBuffer(cb),VK_PIPELINE_BIND_POINT_COMPUTE,pl,0,1,&set,0,nullptr);Event("bind_descriptor_sets",0,1);
  v.vkCmdBindPipeline(VkCommandBuffer(cb),VK_PIPELINE_BIND_POINT_COMPUTE,pipe);Event("bind_pipeline",(uint64_t)module);
  v.vkCmdDispatch(VkCommandBuffer(cb),4,1,1);Event("dispatch_direct",4,1);
  dep.pMemoryBarriers=&hostbar;cb.pipelineBarrier2(dep);Event("result_gpu_to_host_barrier");drain(T1141::Dispatch);Event("dispatch_wait_success",9472);
  assert(T351::Sync(offsets[2],1024,false));Save("output.bin",(unsigned char*)T351::capture_map+offsets[2],1024);
  uint32_t expected[256];memcpy(expected,initial,sizeof expected);for(unsigned i=0;i<256 && uint64_t(i)<=control[0];++i)expected[i]=source[i];
  assert(!memcmp((unsigned char*)T351::capture_map+offsets[2],expected,1024));Save("expected.bin",expected,sizeof expected);
 }catch(const std::runtime_error&){capture_io=false;failed=true;}
 test_sinks(log,-1);scheduler.PopPendingOperations();T1172::observing=false;
 assert(callbacks==(mode=="journal"?0u:1u)); // Exact scheduler's real deferred retirement/callback path.
 }
 const bool success=mode=="success" || mode=="tail" || mode=="max";
 assert(accepted==success && failed!=success && dispatches==unsigned(success));assert(submits==(success?3u:mode=="journal"?1u:2u));
 assert(api_submits==submits);commands.flush();assert(std::filesystem::exists(root+"/dispatch-input-9472/complete")==success);
 if(mode=="invalidate" || mode=="unconfirmed" || mode=="bounds")assert(reads==0);
 Save("prepared-control.bin",control,sizeof control);Save("prepared-source.bin",source,sizeof source);Save("prepared-destination.bin",initial,sizeof initial);
 std::ofstream(root+"/result.json")<<"{\"mode\":\""<<mode<<"\",\"synthetic\":true,\"accepted\":"<<accepted<<",\"dispatches\":"<<dispatches<<",\"scheduler_submits\":"<<submits<<",\"reads\":"<<reads<<",\"invalidates\":"<<invalidates<<",\"callbacks\":"<<callbacks<<",\"writers_frozen_by_capture\":false,\"concurrency_proven_absent\":false}\n";
 T351::Destroy();free(host);v.vkDestroyDescriptorPool(dev,pool,nullptr);v.vkDestroyPipeline(dev,pipe,nullptr);v.vkDestroyPipelineLayout(dev,pl,nullptr);v.vkDestroyDescriptorSetLayout(dev,layout,nullptr);v.vkDestroyShaderModule(dev,module,nullptr);v.vkDestroyDevice(dev,nullptr);v.vkDestroyInstance(inst,nullptr);close(log);
 printf("PASS %s imported GPU bytes, dispatches=%u submits=%u\n",mode.c_str(),dispatches,submits);
}
