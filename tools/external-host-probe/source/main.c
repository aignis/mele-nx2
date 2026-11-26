// SPDX-License-Identifier: MIT
#include <switch.h>
#include <vulkan/vulkan.h>
#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>
#include <string.h>
#include <stdarg.h>
#include <fcntl.h>
#include <unistd.h>
#include <sys/stat.h>
#include <errno.h>
#include "bda_spirv.h"
#define STR1(x) #x
#define STR(x) STR1(x)
#ifndef PROBE_BUILD_ID
#define PROBE_BUILD_ID unversioned
#endif
static FILE *logfile;
static void debug_error(const char *operation, long code) {
    char text[256];
    int n=snprintf(text,sizeof(text),"external-host-probe %s error=%ld\n",operation,code);
    if(n>0) svcOutputDebugString(text,strnlen(text,sizeof(text)));
}
static void record(const char *fmt, ...) {
    char text[1024];
    va_list a, copy; va_start(a,fmt); va_copy(copy,a);
    int n=vsnprintf(text,sizeof(text),fmt,copy); va_end(copy);
    if(n>0) svcOutputDebugString(text,strnlen(text,sizeof(text)));
    if(vfprintf(logfile,fmt,a)<0) debug_error("log.write",errno);
    va_end(a);
    if(fflush(logfile)!=0) debug_error("log.flush",errno);
    if(fsync(fileno(logfile))!=0) debug_error("log.fsync",errno);
}
#define CHECK(x) do { VkResult r=(x); record("%s result=%d\n",#x,r); if(r!=VK_SUCCESS) goto done; } while(0)

// No submissions in capacity trials: every failure can safely release and continue.
static uint64_t capacity_trial(VkDevice device,
                               VkDeviceSize host_alignment, VkDeviceSize size) {
    VkBuffer buffer=VK_NULL_HANDLE;
    VkDeviceMemory memory=VK_NULL_HANDLE;
    void *arena=NULL;
    uint64_t imported=0;
    const char *step="vkCreateBuffer";
    VkResult result=VK_SUCCESS;
    VkExternalMemoryBufferCreateInfo external={.sType=VK_STRUCTURE_TYPE_EXTERNAL_MEMORY_BUFFER_CREATE_INFO,.handleTypes=VK_EXTERNAL_MEMORY_HANDLE_TYPE_HOST_ALLOCATION_BIT_EXT};
    VkBufferCreateInfo bi={.sType=VK_STRUCTURE_TYPE_BUFFER_CREATE_INFO,.pNext=&external,.size=size,.usage=VK_BUFFER_USAGE_TRANSFER_DST_BIT,.sharingMode=VK_SHARING_MODE_EXCLUSIVE};
#define TRIAL(call) do { step=#call; result=(call); record("capacity size=%llu step=%s VkResult=%d\n",(unsigned long long)size,step,result); if(result!=VK_SUCCESS) goto cleanup; } while(0)
    TRIAL(vkCreateBuffer(device,&bi,NULL,&buffer));
    VkMemoryRequirements req; vkGetBufferMemoryRequirements(device,buffer,&req);
    VkDeviceSize alignment=host_alignment;
    if(alignment<req.alignment) alignment=req.alignment;
    if(alignment<sizeof(void*)) alignment=sizeof(void*);
    VkDeviceSize bytes=(req.size+alignment-1)/alignment*alignment;
    step="posix_memalign";
    int error=posix_memalign(&arena,(size_t)alignment,(size_t)bytes);
    record("capacity size=%llu allocation=%llu alignment=%llu step=%s errno=%d\n",(unsigned long long)size,(unsigned long long)bytes,(unsigned long long)alignment,step,error);
    if(error) {result=VK_ERROR_OUT_OF_HOST_MEMORY;goto cleanup;}
    PFN_vkGetMemoryHostPointerPropertiesEXT query=(PFN_vkGetMemoryHostPointerPropertiesEXT)vkGetDeviceProcAddr(device,"vkGetMemoryHostPointerPropertiesEXT");
    step="resolve_vkGetMemoryHostPointerPropertiesEXT";
    if(!query) {result=VK_ERROR_EXTENSION_NOT_PRESENT;goto cleanup;}
    VkMemoryHostPointerPropertiesEXT ptr={.sType=VK_STRUCTURE_TYPE_MEMORY_HOST_POINTER_PROPERTIES_EXT};
    TRIAL(query(device,VK_EXTERNAL_MEMORY_HANDLE_TYPE_HOST_ALLOCATION_BIT_EXT,arena,&ptr));
    uint32_t bits=ptr.memoryTypeBits & req.memoryTypeBits;
    step="memory_type_intersection";
    if(!bits) {result=VK_ERROR_FEATURE_NOT_PRESENT;goto cleanup;}
    uint32_t type=0; while(!(bits&(1u<<type))) type++;
    VkMemoryDedicatedAllocateInfo dedicated={.sType=VK_STRUCTURE_TYPE_MEMORY_DEDICATED_ALLOCATE_INFO,.buffer=buffer};
    VkImportMemoryHostPointerInfoEXT imp={.sType=VK_STRUCTURE_TYPE_IMPORT_MEMORY_HOST_POINTER_INFO_EXT,.pNext=&dedicated,.handleType=VK_EXTERNAL_MEMORY_HANDLE_TYPE_HOST_ALLOCATION_BIT_EXT,.pHostPointer=arena};
    VkMemoryAllocateInfo ai={.sType=VK_STRUCTURE_TYPE_MEMORY_ALLOCATE_INFO,.pNext=&imp,.allocationSize=bytes,.memoryTypeIndex=type};
    TRIAL(vkAllocateMemory(device,&ai,NULL,&memory));
    TRIAL(vkBindBufferMemory(device,buffer,memory,0));
    imported=size;
cleanup:
    record("capacity requested=%llu imported_bound=%llu final_step=%s VkResult=%d\n",(unsigned long long)size,(unsigned long long)imported,step,result);
    if(buffer) vkDestroyBuffer(device,buffer,NULL);
    if(memory) vkFreeMemory(device,memory,NULL);
    free(arena);
    record("capacity released size=%llu\n",(unsigned long long)size);
    return imported;
#undef TRIAL
}

static int run(void) {
    int pass=0, submitted=0; uint64_t maximum=0;
    VkInstance instance=VK_NULL_HANDLE; VkDevice device=VK_NULL_HANDLE;
    VkBuffer buffer=VK_NULL_HANDLE; VkDeviceMemory memory=VK_NULL_HANDLE;
    VkCommandPool pool=VK_NULL_HANDLE; VkFence fence=VK_NULL_HANDLE;
    VkShaderModule shader=VK_NULL_HANDLE;
    VkPipelineLayout layout=VK_NULL_HANDLE;
    VkPipeline pipeline=VK_NULL_HANDLE;
    void *arena=NULL, *mapped=NULL;
    const VkDeviceSize size=64ull*1024*1024;
    VkApplicationInfo app={.sType=VK_STRUCTURE_TYPE_APPLICATION_INFO,.pApplicationName="external-host-probe",.apiVersion=VK_API_VERSION_1_1};
    VkInstanceCreateInfo ici={.sType=VK_STRUCTURE_TYPE_INSTANCE_CREATE_INFO,.pApplicationInfo=&app};
    CHECK(vkCreateInstance(&ici,NULL,&instance));
    VkPhysicalDevice physical[8]; uint32_t count=8;
    CHECK(vkEnumeratePhysicalDevices(instance,&count,physical));
    if(!count) {record("no_physical_devices\n");goto done;}
    VkPhysicalDevice gpu=physical[0];
    VkExtensionProperties extensions[256]; count=256;
    CHECK(vkEnumerateDeviceExtensionProperties(gpu,NULL,&count,extensions));
    int bda_extension=0;
    for(uint32_t i=0;i<count;i++) if(!strcmp(extensions[i].extensionName,VK_KHR_BUFFER_DEVICE_ADDRESS_EXTENSION_NAME)) bda_extension=1;
    int supported=0; for(uint32_t i=0;i<count;i++) if(!strcmp(extensions[i].extensionName,VK_EXT_EXTERNAL_MEMORY_HOST_EXTENSION_NAME)) supported=1;
    record("VK_EXT_external_memory_host supported=%d\n",supported);
    if(!supported) goto done;
    VkPhysicalDeviceExternalMemoryHostPropertiesEXT hp={.sType=VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_EXTERNAL_MEMORY_HOST_PROPERTIES_EXT};
    VkPhysicalDeviceProperties2 props={.sType=VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_PROPERTIES_2,.pNext=&hp};
    vkGetPhysicalDeviceProperties2(gpu,&props);
    record("device=%s driverVersion=%u minImportedHostPointerAlignment=%llu\n",props.properties.deviceName,props.properties.driverVersion,(unsigned long long)hp.minImportedHostPointerAlignment);
    VkPhysicalDeviceMemoryProperties mp; vkGetPhysicalDeviceMemoryProperties(gpu,&mp);
    for(uint32_t i=0;i<mp.memoryTypeCount;i++) record("memoryType=%u flags=0x%x heap=%u\n",i,mp.memoryTypes[i].propertyFlags,mp.memoryTypes[i].heapIndex);
    VkQueueFamilyProperties families[64]; count=64; vkGetPhysicalDeviceQueueFamilyProperties(gpu,&count,families);
    uint32_t family=UINT32_MAX; for(uint32_t i=0;i<count;i++) if(families[i].queueCount && (families[i].queueFlags&VK_QUEUE_COMPUTE_BIT)) {family=i;break;}
    if(family==UINT32_MAX) {record("no_compute_queue\n");goto done;}
    float priority=1; VkDeviceQueueCreateInfo qi={.sType=VK_STRUCTURE_TYPE_DEVICE_QUEUE_CREATE_INFO,.queueFamilyIndex=family,.queueCount=1,.pQueuePriorities=&priority};
    const char *ext[]={VK_EXT_EXTERNAL_MEMORY_HOST_EXTENSION_NAME,VK_KHR_BUFFER_DEVICE_ADDRESS_EXTENSION_NAME};
    VkPhysicalDeviceBufferDeviceAddressFeatures bda={.sType=VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_BUFFER_DEVICE_ADDRESS_FEATURES};
    VkPhysicalDeviceFeatures2 features={.sType=VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_FEATURES_2,.pNext=&bda};
    vkGetPhysicalDeviceFeatures2(gpu,&features);
    record("bufferDeviceAddress supported=%u extension=%d\n",bda.bufferDeviceAddress,bda_extension);
    bda.bufferDeviceAddressCaptureReplay=VK_FALSE;
    bda.bufferDeviceAddressMultiDevice=VK_FALSE;
    VkDeviceCreateInfo di={.sType=VK_STRUCTURE_TYPE_DEVICE_CREATE_INFO,.queueCreateInfoCount=1,.pQueueCreateInfos=&qi,.pNext=bda_extension?&bda:NULL,.enabledExtensionCount=bda_extension?2:1,.ppEnabledExtensionNames=ext};
    CHECK(vkCreateDevice(gpu,&di,NULL,&device));
    VkQueue queue; vkGetDeviceQueue(device,family,0,&queue);
    if(!bda_extension || !bda.bufferDeviceAddress) {record("BufferCache test unavailable: bufferDeviceAddress feature missing\n");goto done;}
    const VkBufferUsageFlags usage=VK_BUFFER_USAGE_VERTEX_BUFFER_BIT|VK_BUFFER_USAGE_INDEX_BUFFER_BIT|VK_BUFFER_USAGE_UNIFORM_BUFFER_BIT|VK_BUFFER_USAGE_STORAGE_BUFFER_BIT|VK_BUFFER_USAGE_INDIRECT_BUFFER_BIT|VK_BUFFER_USAGE_TRANSFER_SRC_BIT|VK_BUFFER_USAGE_TRANSFER_DST_BIT|VK_BUFFER_USAGE_SHADER_DEVICE_ADDRESS_BIT;
    record("BufferCache usage=0x%x size=%llu\n",usage,(unsigned long long)size);
    VkPhysicalDeviceExternalBufferInfo eb={.sType=VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_EXTERNAL_BUFFER_INFO,.usage=usage,.handleType=VK_EXTERNAL_MEMORY_HANDLE_TYPE_HOST_ALLOCATION_BIT_EXT};
    VkExternalBufferProperties ep={.sType=VK_STRUCTURE_TYPE_EXTERNAL_BUFFER_PROPERTIES}; vkGetPhysicalDeviceExternalBufferProperties(gpu,&eb,&ep);
    record("externalMemoryFeatures=0x%x compatibleHandleTypes=0x%x\n",ep.externalMemoryProperties.externalMemoryFeatures,ep.externalMemoryProperties.compatibleHandleTypes);
    if(!(ep.externalMemoryProperties.externalMemoryFeatures&VK_EXTERNAL_MEMORY_FEATURE_IMPORTABLE_BIT)) goto done;
    VkExternalMemoryBufferCreateInfo be={.sType=VK_STRUCTURE_TYPE_EXTERNAL_MEMORY_BUFFER_CREATE_INFO,.handleTypes=VK_EXTERNAL_MEMORY_HANDLE_TYPE_HOST_ALLOCATION_BIT_EXT};
    VkBufferCreateInfo bi={.sType=VK_STRUCTURE_TYPE_BUFFER_CREATE_INFO,.pNext=&be,.size=size,.usage=usage,.sharingMode=VK_SHARING_MODE_EXCLUSIVE};
    CHECK(vkCreateBuffer(device,&bi,NULL,&buffer));
    VkMemoryRequirements req; vkGetBufferMemoryRequirements(device,buffer,&req);
    VkDeviceSize alignment=hp.minImportedHostPointerAlignment;
    if(alignment<req.alignment) alignment=req.alignment;
    if(alignment<sizeof(void*)) alignment=sizeof(void*);
    VkDeviceSize bytes=(req.size+alignment-1)/alignment*alignment;
    record("requested=%llu allocationSize=%llu alignment=%llu source=aligned_heap_standin_guest_arena\n",(unsigned long long)size,(unsigned long long)bytes,(unsigned long long)alignment);
    if(!alignment || (alignment&(alignment-1)) || posix_memalign(&arena,(size_t)alignment,(size_t)bytes)) {record("heap_allocation_failed\n");goto done;}
    PFN_vkGetMemoryHostPointerPropertiesEXT query=(PFN_vkGetMemoryHostPointerPropertiesEXT)vkGetDeviceProcAddr(device,"vkGetMemoryHostPointerPropertiesEXT");
    if(!query) {record("vkGetMemoryHostPointerPropertiesEXT unavailable\n");goto done;}
    VkMemoryHostPointerPropertiesEXT ptr={.sType=VK_STRUCTURE_TYPE_MEMORY_HOST_POINTER_PROPERTIES_EXT};
    record("vkGetMemoryHostPointerPropertiesEXT pointer=%p\n",arena);
    CHECK(query(device,VK_EXTERNAL_MEMORY_HANDLE_TYPE_HOST_ALLOCATION_BIT_EXT,arena,&ptr));
    uint32_t bits=ptr.memoryTypeBits & req.memoryTypeBits;
    record("hostPointerMemoryTypeBits=0x%x bufferMemoryTypeBits=0x%x intersection=0x%x\n",ptr.memoryTypeBits,req.memoryTypeBits,bits);
    uint32_t type=UINT32_MAX;
    for(uint32_t i=0;i<mp.memoryTypeCount;i++) if((bits&(1u<<i)) && (mp.memoryTypes[i].propertyFlags&VK_MEMORY_PROPERTY_HOST_VISIBLE_BIT)) {type=i;if(mp.memoryTypes[i].propertyFlags&VK_MEMORY_PROPERTY_HOST_COHERENT_BIT) break;}
    if(type==UINT32_MAX) {record("no_host_visible_type\n");goto done;}
    int coherent=!!(mp.memoryTypes[type].propertyFlags&VK_MEMORY_PROPERTY_HOST_COHERENT_BIT);
    VkMemoryDedicatedAllocateInfo dedicated={.sType=VK_STRUCTURE_TYPE_MEMORY_DEDICATED_ALLOCATE_INFO,.buffer=buffer};
    VkMemoryAllocateFlagsInfo flags={.sType=VK_STRUCTURE_TYPE_MEMORY_ALLOCATE_FLAGS_INFO,.pNext=&dedicated,.flags=VK_MEMORY_ALLOCATE_DEVICE_ADDRESS_BIT};
    VkImportMemoryHostPointerInfoEXT imp={.sType=VK_STRUCTURE_TYPE_IMPORT_MEMORY_HOST_POINTER_INFO_EXT,.pNext=&flags,.handleType=VK_EXTERNAL_MEMORY_HANDLE_TYPE_HOST_ALLOCATION_BIT_EXT,.pHostPointer=arena};
    VkMemoryAllocateInfo ai={.sType=VK_STRUCTURE_TYPE_MEMORY_ALLOCATE_INFO,.pNext=&imp,.allocationSize=bytes,.memoryTypeIndex=type};
    CHECK(vkAllocateMemory(device,&ai,NULL,&memory));
    CHECK(vkBindBufferMemory(device,buffer,memory,0));
    PFN_vkGetBufferDeviceAddressKHR address_fn=(PFN_vkGetBufferDeviceAddressKHR)vkGetDeviceProcAddr(device,"vkGetBufferDeviceAddressKHR");
    if(!address_fn) {record("vkGetBufferDeviceAddressKHR unavailable\n");goto done;}
    VkBufferDeviceAddressInfo address_info={.sType=VK_STRUCTURE_TYPE_BUFFER_DEVICE_ADDRESS_INFO,.buffer=buffer};
    VkDeviceAddress address=address_fn(device,&address_info);
    record("vkGetBufferDeviceAddress GPU_VA=0x%llx non_null=%d\n",(unsigned long long)address,address!=0);
    if(!address) goto done;
    CHECK(vkMapMemory(device,memory,0,VK_WHOLE_SIZE,0,&mapped));
    // Initialize through the actual host pointer imported into Vulkan.
    uint32_t *initial=arena;
    for(uint32_t i=0;i<size/4;i++) initial[i]=(i*1664525u)^0x13579bdfu;
    VkMappedMemoryRange range={.sType=VK_STRUCTURE_TYPE_MAPPED_MEMORY_RANGE,.memory=memory,.offset=0,.size=VK_WHOLE_SIZE};
    CHECK(vkFlushMappedMemoryRanges(device,1,&range));
    record("selectedMemoryType=%u coherent=%d flush_required=%d invalidate_required=%d\n",type,coherent,!coherent,!coherent);
    record("BDA_shader_roundtrip begin bytes=%llu flush_used=1 invalidate_used=1\n",(unsigned long long)size);
    VkShaderModuleCreateInfo sci={.sType=VK_STRUCTURE_TYPE_SHADER_MODULE_CREATE_INFO,.codeSize=sizeof(bda_spirv),.pCode=bda_spirv};
    CHECK(vkCreateShaderModule(device,&sci,NULL,&shader));
    VkPushConstantRange push={.stageFlags=VK_SHADER_STAGE_COMPUTE_BIT,.offset=0,.size=sizeof(address)};
    VkPipelineLayoutCreateInfo lci={.sType=VK_STRUCTURE_TYPE_PIPELINE_LAYOUT_CREATE_INFO,.pushConstantRangeCount=1,.pPushConstantRanges=&push};
    CHECK(vkCreatePipelineLayout(device,&lci,NULL,&layout));
    VkComputePipelineCreateInfo cpi={.sType=VK_STRUCTURE_TYPE_COMPUTE_PIPELINE_CREATE_INFO,.stage={.sType=VK_STRUCTURE_TYPE_PIPELINE_SHADER_STAGE_CREATE_INFO,.stage=VK_SHADER_STAGE_COMPUTE_BIT,.module=shader,.pName="main"},.layout=layout};
    CHECK(vkCreateComputePipelines(device,VK_NULL_HANDLE,1,&cpi,NULL,&pipeline));
    VkCommandPoolCreateInfo pci={.sType=VK_STRUCTURE_TYPE_COMMAND_POOL_CREATE_INFO,.queueFamilyIndex=family}; CHECK(vkCreateCommandPool(device,&pci,NULL,&pool));
    VkCommandBufferAllocateInfo ca={.sType=VK_STRUCTURE_TYPE_COMMAND_BUFFER_ALLOCATE_INFO,.commandPool=pool,.level=VK_COMMAND_BUFFER_LEVEL_PRIMARY,.commandBufferCount=1};
    VkCommandBuffer cmd; CHECK(vkAllocateCommandBuffers(device,&ca,&cmd));
    VkCommandBufferBeginInfo begin={.sType=VK_STRUCTURE_TYPE_COMMAND_BUFFER_BEGIN_INFO}; CHECK(vkBeginCommandBuffer(cmd,&begin));
    VkMemoryBarrier host_ready={.sType=VK_STRUCTURE_TYPE_MEMORY_BARRIER,.srcAccessMask=VK_ACCESS_HOST_WRITE_BIT,.dstAccessMask=VK_ACCESS_SHADER_READ_BIT|VK_ACCESS_SHADER_WRITE_BIT};
    vkCmdPipelineBarrier(cmd,VK_PIPELINE_STAGE_HOST_BIT,VK_PIPELINE_STAGE_COMPUTE_SHADER_BIT,0,1,&host_ready,0,NULL,0,NULL);
    vkCmdBindPipeline(cmd,VK_PIPELINE_BIND_POINT_COMPUTE,pipeline);
    vkCmdPushConstants(cmd,layout,VK_SHADER_STAGE_COMPUTE_BIT,0,sizeof(address),&address);
    vkCmdDispatch(cmd,4096,1,1);
    VkBufferMemoryBarrier barrier={.sType=VK_STRUCTURE_TYPE_BUFFER_MEMORY_BARRIER,.srcAccessMask=VK_ACCESS_SHADER_WRITE_BIT,.dstAccessMask=VK_ACCESS_HOST_READ_BIT,.srcQueueFamilyIndex=VK_QUEUE_FAMILY_IGNORED,.dstQueueFamilyIndex=VK_QUEUE_FAMILY_IGNORED,.buffer=buffer,.offset=0,.size=size};
    vkCmdPipelineBarrier(cmd,VK_PIPELINE_STAGE_COMPUTE_SHADER_BIT,VK_PIPELINE_STAGE_HOST_BIT,0,0,NULL,1,&barrier,0,NULL);
    CHECK(vkEndCommandBuffer(cmd));
    VkFenceCreateInfo fi={.sType=VK_STRUCTURE_TYPE_FENCE_CREATE_INFO}; CHECK(vkCreateFence(device,&fi,NULL,&fence));
    VkSubmitInfo si={.sType=VK_STRUCTURE_TYPE_SUBMIT_INFO,.commandBufferCount=1,.pCommandBuffers=&cmd};
    CHECK(vkQueueSubmit(queue,1,&si,fence)); submitted=1;
    CHECK(vkWaitForFences(device,1,&fence,VK_TRUE,30000000000ull));
    submitted=0; // Fence completion permits resource destruction without an idle wait.
    CHECK(vkInvalidateMappedMemoryRanges(device,1,&range));
    uint64_t bad=0,first=UINT64_MAX;
    const volatile unsigned char *cpu=arena;
    for(uint64_t i=0;i<size;i++) { uint32_t word=(uint32_t)(i/4); uint32_t pattern=(((word*1664525u)^0x13579bdfu)^0xa5a5a5a5u)+word; unsigned char expected=(pattern>>((i%4)*8))&255; if(cpu[i]!=expected) {if(!bad) first=i;bad++;} }
    record("CPU_shader_BDA_original_pointer_byte_compare bytes=%llu mismatches=%llu first=%llu flush_used=%d invalidate_used=%d\n",(unsigned long long)size,(unsigned long long)bad,(unsigned long long)first,1,1);
    pass=bad==0;
done:
    if(device) {
        if(submitted) {
            // A timed out or failed fence can leave live GPU work. Do not wait again
            // or destroy its resources; process exit reclaims them.
            record("cleanup_skipped_gpu_work_unconfirmed; exiting without vkDeviceWaitIdle\n");
            return 1;
        }
        if(pipeline) vkDestroyPipeline(device,pipeline,NULL);
        if(layout) vkDestroyPipelineLayout(device,layout,NULL);
        if(shader) vkDestroyShaderModule(device,shader,NULL);
        if(mapped) vkUnmapMemory(device,memory);
        if(fence) vkDestroyFence(device,fence,NULL);
        if(pool) vkDestroyCommandPool(device,pool,NULL);
        if(buffer) vkDestroyBuffer(device,buffer,NULL);
        if(memory) vkFreeMemory(device,memory,NULL);
        free(arena); arena=NULL;
        // The shader test and its resources precede all capacity trials.
        if(pass) {
    const unsigned sizes[]={64,256,512,1024,2048,3072,3584};
    for(unsigned i=0;i<sizeof(sizes)/sizeof(sizes[0]);i++) {
        uint64_t tested=capacity_trial(device,hp.minImportedHostPointerAlignment,(VkDeviceSize)sizes[i]*1024*1024);
        if(tested>maximum) maximum=tested;
    }
    record("capacity maximum_imported_bound_tested=%llu not_driver_limit=1\n",(unsigned long long)maximum);
        } else record("capacity skipped: BDA shader roundtrip did not pass\n");
        vkDestroyDevice(device,NULL);
    }
    record("RESULT pass=%d max_imported_allocation_tested=%llu max_cpu_verified_size=%llu buffer_cpu_test_size=67108864 (not_driver_limit)\n",pass,(unsigned long long)maximum,(unsigned long long)(pass?size:0));
    free(arena); if(instance) vkDestroyInstance(instance,NULL);
    return pass?0:1;
}
static int open_run_log(char *path, size_t capacity) {
    if(mkdir("sdmc:/me1",0777)!=0 && errno!=EEXIST) {
        debug_error("mkdir.me1",errno); return -1;
    }
    if(mkdir("sdmc:/me1/probes",0777)!=0 && errno!=EEXIST) {
        debug_error("mkdir.probes",errno); return -1;
    }
    for(unsigned i=0;i<100000;i++) {
        char directory[128];
        snprintf(directory,sizeof(directory),"sdmc:/me1/probes/external-host-run-%05u",i);
        if(mkdir(directory,0777)==0) {
            snprintf(path,capacity,"%s/probe.log",directory);
            int fd=open(path,O_WRONLY|O_CREAT|O_EXCL,0666);
            if(fd<0) debug_error("open.probe.log",errno);
            return fd;
        }
        if(errno!=EEXIST) {debug_error("mkdir.run",errno);return -1;}
    }
    debug_error("run_directories_exhausted",100000);
    return -1;
}
int main(void) {
    Result rc=smInitialize();
    if(R_FAILED(rc)) {debug_error("smInitialize",rc);return 2;}
    // libounce normally mounts sdmc before main. Try it before mounting again.
    char path[160];
    int mounted_here=0;
    int fd=open_run_log(path,sizeof(path));
    if(fd<0) {
        rc=fsdevMountSdmc();
        debug_error("fallback.fsdevMountSdmc.result",rc);
        mounted_here=R_SUCCEEDED(rc);
        fd=open_run_log(path,sizeof(path));
    }
    if(fd<0) {
        debug_error("exit.log_open_failed",2);
        if(mounted_here) fsdevUnmountDevice("sdmc");
        smExit();return 2;
    }
    logfile=fdopen(fd,"w");
    if(!logfile) {
        debug_error("fdopen",errno);
        if(close(fd)!=0) debug_error("close",errno);
        if(mounted_here) fsdevUnmountDevice("sdmc");
        smExit();return 2;
    }
    record("external-host-probe T339 build=" STR(PROBE_BUILD_ID) " %s %s run=%s\n",__DATE__,__TIME__,path);
    int result=run();
    record("exit result=%d\n",result);
    if(fclose(logfile)!=0) debug_error("log.close",errno);
    if(mounted_here) fsdevUnmountDevice("sdmc");
    smExit();return result;
}
