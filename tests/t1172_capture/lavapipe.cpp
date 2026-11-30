// T1271 (reproduccion de captura real): adapt T1172/T1076 runner; no incident replay.
#include "video_core/renderer_vulkan/vk_instance.h"
#include "video_core/renderer_vulkan/vk_scheduler.h"
#include "t351_host_import.h"
#include "t1172_capture.h"
#include <dlfcn.h>
#include <cassert>
#include <cerrno>
#include <sys/stat.h>
#include <stdexcept>
#include <array>

VULKAN_HPP_DEFAULT_DISPATCH_LOADER_DYNAMIC_STORAGE
namespace Vulkan {vk::Result T1141WaitTimeline(vk::Device,vk::Semaphore,u64,u64);}
static std::string mode,root;static unsigned submits,dispatches,reads,invalidates;
extern "C" void test_sinks(int,int);
extern "C" int lift_session_fatal_write(const char*,unsigned long);
extern "C" void t33_submit(uint64_t,unsigned){++submits;}
extern "C" void t33_fatal(const char*,int32_t){throw std::runtime_error("fatal");}
extern "C" int t272_mark(const char*,const char*,uintptr_t,int32_t,uint64_t,uintptr_t){return 0;}
namespace Common {void SetCurrentThreadName(const char*){}}
namespace T1059 {bool FailPersist(const std::string& n){return false;}}
extern "C" ssize_t __real_write(int,const void*,size_t);
extern "C" int __real_fsync(int);
extern "C" int __real_close(int);
extern "C" ssize_t __wrap_write(int f,const void* p,size_t n){return __real_write(f,p,n);}
extern "C" int __wrap_fsync(int f){return __real_fsync(f);}
extern "C" int __wrap_close(int f){return __real_close(f);}
static void Event(const char* n,uint64_t a=0,uint64_t b=0){T1172::Observe(n,a,b);}
// Observe effective Vulkan calls, forwarding to lavapipe without fault injection.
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
 ++api_invalidates;bool inject=false;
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
// Strict preflight in lavapipe.py pins the module and justifies this oracle.
static std::vector<unsigned char> Load(const std::string& path) {
 std::ifstream f(path,std::ios::binary);assert(f.good());
 return {(std::istreambuf_iterator<char>(f)),{}};
}
static uint32_t Word(const std::vector<unsigned char>& b,size_t offset) {
 assert(offset+4<=b.size());uint32_t x;memcpy(&x,b.data()+offset,4);return x;
}
#define OK(x) assert((x)==VK_SUCCESS)
int main(int argc,char** argv){
 assert(argc==4);root=argv[1];mode=argv[2];assert(mode=="success" || mode=="witness");
 const std::string input=argv[3];
 T1172::Snapshot snap;std::array<uint64_t,3> ranges{},original{};
 std::array<std::vector<unsigned char>,3> data;
 std::ifstream metadata(input+"/metadata.txt");assert(metadata.good());
 std::string line;unsigned mask=0;bool groups=false;
 while(std::getline(metadata,line)){
  std::istringstream row(line);std::string tag;row>>tag;
  if(tag=="groups"){row>>snap.groups[0]>>snap.groups[1]>>snap.groups[2];groups=true;}
  else if(tag=="ordinal")row>>snap.ordinal;
  else if(tag=="program")row>>snap.program;
  else if(tag=="key")row>>snap.key;
  else if(tag=="variant")row>>snap.variant;
  else if(tag=="binding"){unsigned i;uint64_t type,buffer,offset,range,adjust,captured,cpu;std::string t;
   row>>i>>t>>type>>t>>buffer>>t>>offset>>t>>range>>t>>adjust>>t>>captured>>t>>cpu;
   assert(row && i<3 && !(mask&(1u<<i)) && type==7 && adjust==0 && range==captured);
   mask|=1u<<i;ranges[i]=range;original[i]=offset;
  }
 }
 assert(groups && mask==7 && snap.ordinal==8000);
 assert(snap.groups[0]==2 && snap.groups[1]==1 && snap.groups[2]==1);
 for(unsigned i=0;i<3;++i)for(unsigned j=i+1;j<3;++j)
  assert(original[i]+ranges[i]<=original[j] || original[j]+ranges[j]<=original[i]);
 assert((ranges==std::array<uint64_t,3>{1152,512,512}));
 for(unsigned i=0;i<3;++i){data[i]=Load(input+"/binding-"+std::to_string(i)+".bin");assert(data[i].size()==ranges[i]);}
 // Auxiliary write witness only: captured source/control/push remain exact.
 // The primary success case always uses every captured byte unchanged.
 if(mode=="witness")for(auto& byte:data[2])byte^=0xa5;
 snap.push=Load(input+"/push.bin");assert(snap.push.size()==120);
 snap.regs=Load(input+"/cs-regs.bin");snap.profile=Load(input+"/profile.bin");
 snap.ud6=Word(snap.push,16);
 const auto packed=Word(snap.push,80);
 const uint32_t adj[3]={(packed&255u)/4,((packed>>8)&255u)/4,((packed>>16)&255u)/4};
 const auto n=Word(data[0],adj[0]*4);
 assert(snap.groups[1]==1 && snap.groups[2]==1);
 auto expected=data[2];unsigned copied=0;
 for(uint64_t i=0;i<uint64_t(snap.groups[0])*64;++i){
  if(i>n)continue; // SPIR-V source load occurs before the ud_6 test.
  uint64_t src=(i+adj[1])*4;assert(src+4<=data[1].size());
  uint32_t bits=Word(data[1],src);
  // Load/shuffle/composite/store are bit-preserving: denormals remain intact.
  // https://docs.vulkan.org/spec/latest/appendices/spirvenv.html
  // Reject NaNs (signaling-to-quiet conversion may change payload bits).
  assert((bits&0x7f800000)!=0x7f800000 || (bits&0x7fffff)==0);
  if(i>=snap.ud6)continue;uint64_t dst=(i+adj[2])*4;assert(dst+4<=expected.size());
  memcpy(expected.data()+dst,data[1].data()+src,4);++copied;
 }
 assert(copied);
 unsigned changed=0;for(size_t i=0;i<expected.size();++i)changed+=expected[i]!=data[2][i];
 assert(mode!="witness" || changed>0);
 int log=open((root+"/cpu.log").c_str(),O_WRONLY|O_CREAT|O_EXCL,0600);assert(log>=0);test_sinks(log,-1);
 const std::string label="T1271 ordinal 8000, mode="+mode+"; witness alters destination only; not crash reproduction\n";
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
 commands.open(root+"/effective-commands.txt");commands<<"Real captured inputs; descriptor-equivalent compact offsets, not original arena offsets or crash replay\n";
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
 std::ofstream(root+"/device.txt")<<"Real captured data, compact descriptor placement\n"<<prop.deviceName<<"\napi "<<prop.apiVersion<<" driver "<<prop.driverVersion<<"\n";
 auto spv=Load(input+"/effective.spv");
 // Module SHA256 and complete file integrity are checked by lavapipe.py.
 VkShaderModuleCreateInfo mc{VK_STRUCTURE_TYPE_SHADER_MODULE_CREATE_INFO};mc.codeSize=spv.size();mc.pCode=(const uint32_t*)spv.data();VkShaderModule module;OK(v.vkCreateShaderModule(dev,&mc,nullptr,&module));
 VkDescriptorSetLayoutBinding bindings[3]{};for(unsigned i=0;i<3;++i)bindings[i]={i,VK_DESCRIPTOR_TYPE_STORAGE_BUFFER,1,VK_SHADER_STAGE_COMPUTE_BIT,nullptr};
 VkDescriptorSetLayoutCreateInfo lc{VK_STRUCTURE_TYPE_DESCRIPTOR_SET_LAYOUT_CREATE_INFO};lc.bindingCount=3;lc.pBindings=bindings;VkDescriptorSetLayout layout;OK(v.vkCreateDescriptorSetLayout(dev,&lc,nullptr,&layout));
 VkPushConstantRange pc{VK_SHADER_STAGE_COMPUTE_BIT,0,uint32_t(snap.push.size())};VkPipelineLayoutCreateInfo plc{VK_STRUCTURE_TYPE_PIPELINE_LAYOUT_CREATE_INFO};plc.setLayoutCount=1;plc.pSetLayouts=&layout;plc.pushConstantRangeCount=1;plc.pPushConstantRanges=&pc;VkPipelineLayout pl;OK(v.vkCreatePipelineLayout(dev,&plc,nullptr,&pl));
 VkComputePipelineCreateInfo pci{VK_STRUCTURE_TYPE_COMPUTE_PIPELINE_CREATE_INFO};pci.stage={VK_STRUCTURE_TYPE_PIPELINE_SHADER_STAGE_CREATE_INFO,nullptr,0,VK_SHADER_STAGE_COMPUTE_BIT,module,"main",nullptr};pci.layout=pl;VkPipeline pipe;OK(v.vkCreateComputePipelines(dev,VK_NULL_HANDLE,1,&pci,nullptr,&pipe));
 commands<<"created_compute_pipeline pipeline="<<(uint64_t)pipe<<" module="<<(uint64_t)module<<" entry=main layout="<<(uint64_t)pl<<" spirv_sha1="<<T1059::Hash(spv.data(),spv.size())<<"\n";
 VkDescriptorPoolSize size{VK_DESCRIPTOR_TYPE_STORAGE_BUFFER,3};VkDescriptorPoolCreateInfo poolci{VK_STRUCTURE_TYPE_DESCRIPTOR_POOL_CREATE_INFO};poolci.maxSets=1;poolci.poolSizeCount=1;poolci.pPoolSizes=&size;VkDescriptorPool pool;OK(v.vkCreateDescriptorPool(dev,&poolci,nullptr,&pool));
 VkDescriptorSetAllocateInfo da{VK_STRUCTURE_TYPE_DESCRIPTOR_SET_ALLOCATE_INFO,nullptr,pool,1,&layout};VkDescriptorSet set;OK(v.vkAllocateDescriptorSets(dev,&da,&set));
 const uint64_t offsets[]={0,4096,8192};VkDescriptorBufferInfo infos[3]{};VkWriteDescriptorSet ws[3]{};
 for(unsigned i=0;i<3;++i){infos[i]={T351::imported.buffer,offsets[i],ranges[i]};ws[i]={VK_STRUCTURE_TYPE_WRITE_DESCRIPTOR_SET,nullptr,set,i,0,1,VK_DESCRIPTOR_TYPE_STORAGE_BUFFER,nullptr,&infos[i],nullptr};}v.vkUpdateDescriptorSets(dev,3,ws,0,nullptr);
 for(unsigned i=0;i<3;++i)commands<<"vkUpdateDescriptorSets set="<<(uint64_t)set<<" binding="<<i<<" type="<<int(ws[i].descriptorType)<<" buffer="<<(uint64_t)infos[i].buffer<<" offset="<<infos[i].offset<<" range="<<infos[i].range<<"\n";
 snap.module=(uint64_t)module;snap.spv=spv;snap.cpu_base=(uint64_t)T351::capture_map;
 for(unsigned i=0;i<3;++i){snap.bindings.push_back({(uint64_t)T351::imported.buffer,offsets[i],ranges[i],i,0,VK_DESCRIPTOR_TYPE_STORAGE_BUFFER});
  commands<<"placement binding="<<i<<" original="<<original[i]<<" replay="<<offsets[i]<<" range="<<ranges[i]<<"\n";}
 bool accepted=false,failed=false;unsigned callbacks=0;std::vector<std::vector<unsigned char>> bytes;
 {
 Vulkan::Instance instance{vk::PhysicalDevice(phys),vk::Device(dev),vk::Queue(queue),qi};Vulkan::Scheduler scheduler(instance);
 T1172::observing=true;
 auto drain=[&](T1141::Phase phase){T1141::Drain(snap.ordinal,phase,lift_session_fatal_write,[&]{Vulkan::SubmitInfo info{};scheduler.Flush(info);return info.signal_ticks[0];},[&](uint64_t tick){auto rc=Vulkan::T1141WaitTimeline(vk::Device(dev),scheduler.GetMasterSemaphore()->Handle(),tick,UINT64_MAX);return int32_t(rc);},[](const char*,int32_t){throw std::runtime_error("drain rejected");});};
 drain(T1141::Previous);
 auto cb=scheduler.CommandBuffer();
 for(unsigned i=0;i<3;++i)v.vkCmdUpdateBuffer(VkCommandBuffer(cb),T351::imported.buffer,offsets[i],ranges[i],data[i].data());
 scheduler.DeferOperation([&]{++callbacks;});
 vk::MemoryBarrier2 hostbar{.srcStageMask=vk::PipelineStageFlagBits2::eAllCommands,.srcAccessMask=vk::AccessFlagBits2::eMemoryWrite,.dstStageMask=vk::PipelineStageFlagBits2::eHost,.dstAccessMask=vk::AccessFlagBits2::eHostRead};
 vk::DependencyInfo dep{.memoryBarrierCount=1,.pMemoryBarriers=&hostbar};cb.pipelineBarrier2(dep);Event("gpu_to_host_barrier");
 try {
  drain(T1141::Preparation);snap.tick=T1141::success_tick;
  bool ok=T1172::ReadInputs(snap,T351::imported.size,[&](uint64_t a,uint64_t n){++invalidates;bool rc=T351::Sync(a,n,false);Event("invalidate",a,rc);return rc;},[&](uint64_t a,void* p,size_t n){++reads;memcpy(p,(unsigned char*)T351::capture_map+a,n);return true;},bytes);
  if(!ok)throw std::runtime_error("read rejected");
  for(unsigned i=0;i<3;++i)assert(bytes[i]==data[i]);
  Event("inputs_verified",snap.ordinal,snap.tick);accepted=true;
  // Preparation visibility to the shader, separate from HOST_READ visibility.
  cb=scheduler.CommandBuffer();vk::MemoryBarrier2 shaderbar{.srcStageMask=vk::PipelineStageFlagBits2::eAllCommands,.srcAccessMask=vk::AccessFlagBits2::eMemoryWrite,.dstStageMask=vk::PipelineStageFlagBits2::eComputeShader,.dstAccessMask=vk::AccessFlagBits2::eShaderRead|vk::AccessFlagBits2::eShaderWrite};
  dep.pMemoryBarriers=&shaderbar;cb.pipelineBarrier2(dep);Event("descriptor_barriers");
  v.vkCmdPushConstants(VkCommandBuffer(cb),pl,VK_SHADER_STAGE_COMPUTE_BIT,0,snap.push.size(),snap.push.data());Event("push_constants",0,snap.push.size());
  v.vkCmdBindDescriptorSets(VkCommandBuffer(cb),VK_PIPELINE_BIND_POINT_COMPUTE,pl,0,1,&set,0,nullptr);Event("bind_descriptor_sets",0,1);
  v.vkCmdBindPipeline(VkCommandBuffer(cb),VK_PIPELINE_BIND_POINT_COMPUTE,pipe);Event("bind_pipeline",(uint64_t)module);
  v.vkCmdDispatch(VkCommandBuffer(cb),snap.groups[0],snap.groups[1],snap.groups[2]);Event("dispatch_direct",snap.groups[0],1);
  dep.pMemoryBarriers=&hostbar;cb.pipelineBarrier2(dep);Event("result_gpu_to_host_barrier");drain(T1141::Dispatch);Event("dispatch_wait_success",snap.ordinal);
  for(unsigned i=0;i<3;++i){assert(T351::Sync(offsets[i],ranges[i],false));
   auto* actual=(unsigned char*)T351::capture_map+offsets[i];
   Save("after-binding-"+std::to_string(i)+".bin",actual,ranges[i]);
   assert(!memcmp(actual,i==2?expected.data():data[i].data(),ranges[i]));
  }
  Save("expected.bin",expected.data(),expected.size());
 }catch(const std::runtime_error& e){fprintf(stderr,"%s\n",e.what());failed=true;}
 test_sinks(log,-1);scheduler.PopPendingOperations();T1172::observing=false;
 assert(callbacks==1); // Exact scheduler's real deferred retirement/callback path.
 }
 assert(accepted && !failed && dispatches==1 && submits==3);
 assert(api_submits==submits);commands.flush();
 std::ofstream(root+"/result.json")<<"{\"status\":\"PASS\",\"mode\":\""<<mode<<"\",\"real_inputs\":"<<(mode=="success")<<",\"changed_destination_bytes\":"<<changed<<",\"ordinal\":"<<snap.ordinal<<",\"copied_words\":"<<copied<<",\"N\":"<<n<<",\"ud6\":"<<snap.ud6<<",\"destination_bytes_compared\":"<<ranges[2]<<",\"inputs_unchanged\":true,\"original_offsets_preserved\":false,\"dispatches\":"<<dispatches<<",\"scheduler_submits\":"<<submits<<",\"api_invalidates\":"<<api_invalidates<<",\"crash_reproduction\":false}\n";
 T351::Destroy();free(host);v.vkDestroyDescriptorPool(dev,pool,nullptr);v.vkDestroyPipeline(dev,pipe,nullptr);v.vkDestroyPipelineLayout(dev,pl,nullptr);v.vkDestroyDescriptorSetLayout(dev,layout,nullptr);v.vkDestroyShaderModule(dev,module,nullptr);v.vkDestroyDevice(dev,nullptr);v.vkDestroyInstance(inst,nullptr);close(log);
 printf("PASS %s imported GPU bytes, dispatches=%u submits=%u\n",mode.c_str(),dispatches,submits);
}
