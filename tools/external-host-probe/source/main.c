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
static char transcript[512 * 1024];
static size_t transcript_used;
static int transcript_truncated;
static int applet_ready;
static void debug_error(const char *operation, long code) {
    char text[256];
    int n=snprintf(text,sizeof(text),"external-host-probe %s error=%ld\n",operation,code);
    if(n>0) svcOutputDebugString(text,strnlen(text,sizeof(text)));
}
static void record(const char *fmt, ...) {
    char text[1024];
    va_list a, copy; va_start(a,fmt); va_copy(copy,a);
    int n=vsnprintf(text,sizeof(text),fmt,copy); va_end(copy);
    size_t length=strnlen(text,sizeof(text));
    size_t available=sizeof(transcript)-1-transcript_used;
    size_t copied=length<available?length:available;
    memcpy(transcript+transcript_used,text,copied);
    transcript_used+=copied;
    transcript[transcript_used]=0;
    if(copied<length) transcript_truncated=1;
    if(n>0) svcOutputDebugString(text,strnlen(text,sizeof(text)));
    if(vfprintf(logfile,fmt,a)<0) debug_error("log.write",errno);
    va_end(a);
    if(fflush(logfile)!=0) debug_error("log.flush",errno);
    if(fsync(fileno(logfile))!=0) debug_error("log.fsync",errno);
}
#define CHECK(x) do { VkResult r=(x); record("%s result=%d\n",#x,r); if(r!=VK_SUCCESS) goto done; } while(0)

#define BYTES (64ull*1024*1024)
#define LANES 262144u
#define PASSES 16u
typedef struct { VkBuffer b; VkDeviceMemory m; void *map; void *host; VkDeviceAddress addr; } Buffer;
static VkDevice device;
static VkPhysicalDeviceMemoryProperties mp;
static int make_buffer(Buffer *b, int kind) {
    VkExternalMemoryBufferCreateInfo ext={.sType=VK_STRUCTURE_TYPE_EXTERNAL_MEMORY_BUFFER_CREATE_INFO,.handleTypes=VK_EXTERNAL_MEMORY_HANDLE_TYPE_HOST_ALLOCATION_BIT_EXT};
    VkBufferCreateInfo bi={.sType=VK_STRUCTURE_TYPE_BUFFER_CREATE_INFO,.pNext=kind==2?&ext:NULL,.size=BYTES+LANES*4,.usage=VK_BUFFER_USAGE_STORAGE_BUFFER_BIT|VK_BUFFER_USAGE_TRANSFER_SRC_BIT|VK_BUFFER_USAGE_TRANSFER_DST_BIT|VK_BUFFER_USAGE_SHADER_DEVICE_ADDRESS_BIT};
    CHECK(vkCreateBuffer(device,&bi,NULL,&b->b));
    VkMemoryRequirements req; vkGetBufferMemoryRequirements(device,b->b,&req);
    uint32_t type=UINT32_MAX, bits=req.memoryTypeBits;
    VkMemoryHostPointerPropertiesEXT hp={.sType=VK_STRUCTURE_TYPE_MEMORY_HOST_POINTER_PROPERTIES_EXT};
    if(kind==2) {
        if(req.alignment>4096 || (4096%req.alignment)) {record("4KB alignment incompatible with buffer requirements\n");goto done;}
        if(posix_memalign(&b->host,4096,(req.size+4095)&~4095ull)) goto done;
        PFN_vkGetMemoryHostPointerPropertiesEXT get=(PFN_vkGetMemoryHostPointerPropertiesEXT)vkGetDeviceProcAddr(device,"vkGetMemoryHostPointerPropertiesEXT");
        if(!get) goto done;
        CHECK(get(device,VK_EXTERNAL_MEMORY_HANDLE_TYPE_HOST_ALLOCATION_BIT_EXT,b->host,&hp));
        bits &= hp.memoryTypeBits;
        if(mp.memoryTypeCount<=2 || !(bits&(1u<<2)) || !(mp.memoryTypes[2].propertyFlags&VK_MEMORY_PROPERTY_HOST_VISIBLE_BIT) || (mp.memoryTypes[2].propertyFlags&VK_MEMORY_PROPERTY_HOST_COHERENT_BIT)) {record("required noncoherent type2 unavailable bits=%x\n",bits);goto done;}
        type=2;
    } else {
        type=(uint32_t)kind;
        VkMemoryPropertyFlags required=kind==0?VK_MEMORY_PROPERTY_DEVICE_LOCAL_BIT:
            VK_MEMORY_PROPERTY_HOST_VISIBLE_BIT|VK_MEMORY_PROPERTY_HOST_COHERENT_BIT;
        if(type>=mp.memoryTypeCount || !(bits&(1u<<type)) ||
           (mp.memoryTypes[type].propertyFlags&required)!=required) {
            record("required exact memory type %u unavailable\n",type); goto done;
        }
    }
    if(type==UINT32_MAX) goto done;
    record("buffer kind=%d type=%u flags=%x allocation=%llu alignment=4096\n",kind,type,mp.memoryTypes[type].propertyFlags,(unsigned long long)req.size);
    VkImportMemoryHostPointerInfoEXT import={.sType=VK_STRUCTURE_TYPE_IMPORT_MEMORY_HOST_POINTER_INFO_EXT,.handleType=VK_EXTERNAL_MEMORY_HANDLE_TYPE_HOST_ALLOCATION_BIT_EXT,.pHostPointer=b->host};
    VkMemoryAllocateFlagsInfo flags={.sType=VK_STRUCTURE_TYPE_MEMORY_ALLOCATE_FLAGS_INFO,.pNext=kind==2?&import:NULL,.flags=VK_MEMORY_ALLOCATE_DEVICE_ADDRESS_BIT};
    VkMemoryAllocateInfo ai={.sType=VK_STRUCTURE_TYPE_MEMORY_ALLOCATE_INFO,.pNext=&flags,.allocationSize=req.size,.memoryTypeIndex=type};
    CHECK(vkAllocateMemory(device,&ai,NULL,&b->m)); CHECK(vkBindBufferMemory(device,b->b,b->m,0));
    if(kind) CHECK(vkMapMemory(device,b->m,0,VK_WHOLE_SIZE,0,&b->map));
    VkBufferDeviceAddressInfo address={.sType=VK_STRUCTURE_TYPE_BUFFER_DEVICE_ADDRESS_INFO,.buffer=b->b};
    PFN_vkGetBufferDeviceAddressKHR getaddr=(PFN_vkGetBufferDeviceAddressKHR)vkGetDeviceProcAddr(device,"vkGetBufferDeviceAddressKHR");
    if(!getaddr || !(b->addr=getaddr(device,&address))) goto done;
    return 1;
done: return 0;
}
static void clocks(const char *where) {
    Result cr=clkrstInitialize(); record("%s clkrstInitialize rc=0x%x\n",where,cr);
    const PcvModuleId ids[]={PcvModuleId_CpuBus,PcvModuleId_GPU,PcvModuleId_EMC};
    const PcvModule mods[]={PcvModule_CpuBus,PcvModule_GPU,PcvModule_EMC};
    const char *names[]={"CPU","GPU","EMC"};
    for(int i=0;i<3;i++) {
        u32 hz=0; Result r=cr;
        if(R_SUCCEEDED(cr)) {ClkrstSession session; r=clkrstOpenSession(&session,ids[i],3);record("%s %s clkrstOpen rc=0x%x\n",where,names[i],r);if(R_SUCCEEDED(r)){r=clkrstGetClockRate(&session,&hz);clkrstCloseSession(&session);}}
        record("%s %s clkrst rc=0x%x hz=%u\n",where,names[i],r,hz);
        if(R_FAILED(r)) {Result init=pcvInitialize(); record("pcvInitialize rc=0x%x\n",init);if(R_SUCCEEDED(init)){hz=0;r=pcvGetClockRate(mods[i],&hz);record("%s %s pcv rc=0x%x hz=%u\n",where,names[i],r,hz);pcvExit();}}
    }
    if(R_SUCCEEDED(cr)) clkrstExit();
}
static int run(void) {
    int pass=0;
    VkInstance instance=VK_NULL_HANDLE;
    VkCommandPool pool=0; VkShaderModule shader=0; VkPipelineLayout layout=0; VkPipeline pipeline=0; VkQueryPool queries=0;
    Buffer buffers[3]={0};
    VkApplicationInfo app={.sType=VK_STRUCTURE_TYPE_APPLICATION_INFO,.pApplicationName="probe-atomics-memtypes",.apiVersion=VK_API_VERSION_1_1};
    VkInstanceCreateInfo ici={.sType=VK_STRUCTURE_TYPE_INSTANCE_CREATE_INFO,.pApplicationInfo=&app};
    Result applet_rc=appletInitialize();
    record("appletInitialize rc=0x%x\n",applet_rc);
    if(R_FAILED(applet_rc)) goto done;
    applet_ready=1;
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
    VkPhysicalDeviceMaintenance4Properties maintenance={.sType=VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_MAINTENANCE_4_PROPERTIES};
    hp.pNext=&maintenance;
    VkPhysicalDeviceProperties2 props={.sType=VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_PROPERTIES_2,.pNext=&hp};
    vkGetPhysicalDeviceProperties2(gpu,&props);
    record("device=%s driverVersion=%u minImportedHostPointerAlignment=%llu\n",props.properties.deviceName,props.properties.driverVersion,(unsigned long long)hp.minImportedHostPointerAlignment);
    int maintenance_supported=0;
    for(uint32_t i=0;i<count;i++) if(!strcmp(extensions[i].extensionName,VK_KHR_MAINTENANCE_4_EXTENSION_NAME)) maintenance_supported=1;
    record("maxBufferSize=%llu maintenance4_supported=%d nonCoherentAtomSize=%llu\n",(unsigned long long)maintenance.maxBufferSize,maintenance_supported,(unsigned long long)props.properties.limits.nonCoherentAtomSize);
     vkGetPhysicalDeviceMemoryProperties(gpu,&mp);
    for(uint32_t i=0;i<mp.memoryTypeCount;i++) record("memoryType=%u flags=0x%x heap=%u\n",i,mp.memoryTypes[i].propertyFlags,mp.memoryTypes[i].heapIndex);
    if(!mp.memoryTypeCount || !(mp.memoryTypes[0].propertyFlags&VK_MEMORY_PROPERTY_DEVICE_LOCAL_BIT)) {record("type0_not_DeviceLocal\n");goto done;}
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

    if(hp.minImportedHostPointerAlignment>4096 || !families[family].timestampValidBits || !props.properties.limits.timestampComputeAndGraphics) {record("required 4KB import/timestamps unsupported\n");goto done;}
    for(int i=0;i<3;i++) if(!make_buffer(&buffers[i],i)) goto done;
    for(uint32_t i=0;i<BYTES/4;i++) {((uint32_t*)buffers[1].map)[i]=i;((uint32_t*)buffers[2].host)[i]=i;}
    VkMappedMemoryRange range={.sType=VK_STRUCTURE_TYPE_MAPPED_MEMORY_RANGE,.memory=buffers[2].m,.size=VK_WHOLE_SIZE};
    CHECK(vkFlushMappedMemoryRanges(device,1,&range));
    VkShaderModuleCreateInfo sci={.sType=VK_STRUCTURE_TYPE_SHADER_MODULE_CREATE_INFO,.codeSize=sizeof(bda_spirv),.pCode=bda_spirv}; CHECK(vkCreateShaderModule(device,&sci,NULL,&shader));
    VkPushConstantRange push={.stageFlags=VK_SHADER_STAGE_COMPUTE_BIT,.size=20};
    VkPipelineLayoutCreateInfo lci={.sType=VK_STRUCTURE_TYPE_PIPELINE_LAYOUT_CREATE_INFO,.pushConstantRangeCount=1,.pPushConstantRanges=&push}; CHECK(vkCreatePipelineLayout(device,&lci,NULL,&layout));
    VkComputePipelineCreateInfo cpi={.sType=VK_STRUCTURE_TYPE_COMPUTE_PIPELINE_CREATE_INFO,.stage={.sType=VK_STRUCTURE_TYPE_PIPELINE_SHADER_STAGE_CREATE_INFO,.stage=VK_SHADER_STAGE_COMPUTE_BIT,.module=shader,.pName="main"},.layout=layout}; CHECK(vkCreateComputePipelines(device,0,1,&cpi,NULL,&pipeline));
    VkCommandPoolCreateInfo pci={.sType=VK_STRUCTURE_TYPE_COMMAND_POOL_CREATE_INFO,.flags=VK_COMMAND_POOL_CREATE_RESET_COMMAND_BUFFER_BIT,.queueFamilyIndex=family}; CHECK(vkCreateCommandPool(device,&pci,NULL,&pool));
    VkCommandBufferAllocateInfo ca={.sType=VK_STRUCTURE_TYPE_COMMAND_BUFFER_ALLOCATE_INFO,.commandPool=pool,.level=VK_COMMAND_BUFFER_LEVEL_PRIMARY,.commandBufferCount=1}; VkCommandBuffer cmd; CHECK(vkAllocateCommandBuffers(device,&ca,&cmd));
    VkQueryPoolCreateInfo qc={.sType=VK_STRUCTURE_TYPE_QUERY_POOL_CREATE_INFO,.queryType=VK_QUERY_TYPE_TIMESTAMP,.queryCount=2}; CHECK(vkCreateQueryPool(device,&qc,NULL,&queries));
    VkCommandBufferBeginInfo begin={.sType=VK_STRUCTURE_TYPE_COMMAND_BUFFER_BEGIN_INFO};
    CHECK(vkBeginCommandBuffer(cmd,&begin));
    VkBufferCopy copy={.size=BYTES}; vkCmdCopyBuffer(cmd,buffers[1].b,buffers[0].b,1,&copy);
    CHECK(vkEndCommandBuffer(cmd));
    VkSubmitInfo submit={.sType=VK_STRUCTURE_TYPE_SUBMIT_INFO,.commandBufferCount=1,.pCommandBuffers=&cmd};
    CHECK(vkQueueSubmit(queue,1,&submit,0)); CHECK(vkQueueWaitIdle(queue));
    record("atomic_GBps=logical_RMW_8_bytes_per_op not_bus_traffic\n");
    record("T517 input_bytes=%llu passes=%u timestampPeriod_ns=%f validBits=%u staging_copy_excluded=1 GB=decimal\n",BYTES,PASSES,props.properties.limits.timestampPeriod,families[family].timestampValidBits);
    Result normal=appletSetCpuBoostMode(ApmCpuBoostMode_Normal);
    record("mode=Normal request rc=0x%x\n",normal);
    if(R_FAILED(normal)) goto done;
    svcSleepThread(500000000); clocks("Normal");
    const char *paths[]={"DEVICE_LOCAL","Stream_type1","Imported_type2"};
    const char *operations[]={"read","write","atomicAdd"};
    // Atomics contend on one uint across 64 workgroups; avoid a multi-second TDR.
    const uint32_t atomic_lanes=4096;
    for(uint32_t op=0;op<3;op++) {
        double total[3]={0};
        for(int trial=0;trial<5;trial++) for(int order=0;order<3;order++) {
            int index=(order+trial)%3;
            CHECK(vkResetCommandBuffer(cmd,0)); CHECK(vkBeginCommandBuffer(cmd,&begin));
            vkCmdResetQueryPool(cmd,queries,0,2);
            VkMemoryBarrier reset_ready={.sType=VK_STRUCTURE_TYPE_MEMORY_BARRIER,.srcAccessMask=VK_ACCESS_MEMORY_WRITE_BIT|VK_ACCESS_MEMORY_READ_BIT,.dstAccessMask=VK_ACCESS_TRANSFER_WRITE_BIT};
            vkCmdPipelineBarrier(cmd,VK_PIPELINE_STAGE_ALL_COMMANDS_BIT,VK_PIPELINE_STAGE_TRANSFER_BIT,0,1,&reset_ready,0,NULL,0,NULL);
            if(op) vkCmdFillBuffer(cmd,buffers[index].b,0,op==2?4:BYTES,op==2?0:0xdeadbeefu);
            VkMemoryBarrier ready={.sType=VK_STRUCTURE_TYPE_MEMORY_BARRIER,.srcAccessMask=VK_ACCESS_HOST_WRITE_BIT|VK_ACCESS_TRANSFER_WRITE_BIT|VK_ACCESS_SHADER_WRITE_BIT|VK_ACCESS_TRANSFER_READ_BIT,.dstAccessMask=VK_ACCESS_SHADER_READ_BIT|VK_ACCESS_SHADER_WRITE_BIT};
            vkCmdPipelineBarrier(cmd,VK_PIPELINE_STAGE_ALL_COMMANDS_BIT|VK_PIPELINE_STAGE_HOST_BIT,VK_PIPELINE_STAGE_COMPUTE_SHADER_BIT,0,1,&ready,0,NULL,0,NULL);
            vkCmdBindPipeline(cmd,VK_PIPELINE_BIND_POINT_COMPUTE,pipeline);
            VkDeviceAddress addresses[]={buffers[index].addr,buffers[1].addr+BYTES};
            vkCmdPushConstants(cmd,layout,VK_SHADER_STAGE_COMPUTE_BIT,0,16,addresses);
            vkCmdPushConstants(cmd,layout,VK_SHADER_STAGE_COMPUTE_BIT,16,4,&op);
            vkCmdWriteTimestamp(cmd,VK_PIPELINE_STAGE_TOP_OF_PIPE_BIT,queries,0);
            for(unsigned p=0;p<PASSES;p++) {
                vkCmdDispatch(cmd,(op==2?atomic_lanes:LANES)/64,1,1);
                VkMemoryBarrier repeat={.sType=VK_STRUCTURE_TYPE_MEMORY_BARRIER,.srcAccessMask=VK_ACCESS_SHADER_WRITE_BIT,.dstAccessMask=VK_ACCESS_SHADER_READ_BIT|VK_ACCESS_SHADER_WRITE_BIT};
                vkCmdPipelineBarrier(cmd,VK_PIPELINE_STAGE_COMPUTE_SHADER_BIT,VK_PIPELINE_STAGE_COMPUTE_SHADER_BIT,0,1,&repeat,0,NULL,0,NULL);
            }
            vkCmdWriteTimestamp(cmd,VK_PIPELINE_STAGE_BOTTOM_OF_PIPE_BIT,queries,1);
            VkMemoryBarrier read={.sType=VK_STRUCTURE_TYPE_MEMORY_BARRIER,.srcAccessMask=VK_ACCESS_SHADER_WRITE_BIT,.dstAccessMask=VK_ACCESS_HOST_READ_BIT|VK_ACCESS_TRANSFER_READ_BIT};
            vkCmdPipelineBarrier(cmd,VK_PIPELINE_STAGE_COMPUTE_SHADER_BIT,VK_PIPELINE_STAGE_HOST_BIT|VK_PIPELINE_STAGE_TRANSFER_BIT,0,1,&read,0,NULL,0,NULL);
            // Device-local validation copy is outside GPU timestamps.
            if(op && index==0) {
                VkBufferCopy validation={.size=op==2?4:BYTES};
                vkCmdCopyBuffer(cmd,buffers[0].b,buffers[1].b,1,&validation);
                VkMemoryBarrier host={.sType=VK_STRUCTURE_TYPE_MEMORY_BARRIER,.srcAccessMask=VK_ACCESS_TRANSFER_WRITE_BIT,.dstAccessMask=VK_ACCESS_HOST_READ_BIT};
                vkCmdPipelineBarrier(cmd,VK_PIPELINE_STAGE_TRANSFER_BIT,VK_PIPELINE_STAGE_HOST_BIT,0,1,&host,0,NULL,0,NULL);
            }
            CHECK(vkEndCommandBuffer(cmd)); CHECK(vkQueueSubmit(queue,1,&submit,0)); CHECK(vkQueueWaitIdle(queue));
            uint64_t ts[2]; CHECK(vkGetQueryPoolResults(device,queries,0,2,sizeof(ts),ts,8,VK_QUERY_RESULT_64_BIT|VK_QUERY_RESULT_WAIT_BIT));
            uint32_t bits=families[family].timestampValidBits; uint64_t mask=bits==64?UINT64_MAX:((1ull<<bits)-1);
            double ms=((ts[1]-ts[0])&mask)*props.properties.limits.timestampPeriod/1e6;
            if(op && index==2) CHECK(vkInvalidateMappedMemoryRanges(device,1,&range));
            unsigned bad=0;
            uint32_t *out=op ? (uint32_t*)buffers[index==0?1:index].map : (uint32_t*)((char*)buffers[1].map+BYTES);
            uint32_t words=op==2?1:(op==1?BYTES/4:LANES);
            for(uint32_t i=0;i<words;i++) {
                uint32_t expected=op==2?atomic_lanes*PASSES:(op==1?i:64u*i+LANES*2016u);
                if(out[i]!=expected) bad++;
            }
            double bytes=op==2?(double)atomic_lanes*PASSES*8:(double)BYTES*PASSES;
            record("mode=Normal op=%s trial=%d path=%s gpu_ms=%.6f GBps=%.3f Mops=%.3f mismatches=%u warmup=%d\n",operations[op],trial,paths[index],ms,bytes/ms/1e6,op==2?(double)atomic_lanes*PASSES/ms/1000:0,bad,trial==0);
            if(bad || ms<=0) goto done;
            if(trial) total[index]+=ms;
        }
        for(int i=0;i<3;i++) {
            double ms=total[i]/4;
            double bytes=op==2?(double)atomic_lanes*PASSES*8:(double)BYTES*PASSES;
            record("SUMMARY mode=Normal op=%s path=%s gpu_ms=%.6f GBps=%.3f ratio_ms_vs_DEVICE_LOCAL=%.6f ratio_GBps_vs_DEVICE_LOCAL=%.6f\n",operations[op],paths[i],ms,bytes/ms/1e6,total[i]/total[0],total[0]/total[i]);
        }
        clocks("after_load");
    }
    pass=1;
done:
    if(applet_ready) record("restore Normal rc=0x%x\n",appletSetCpuBoostMode(ApmCpuBoostMode_Normal));
    if(device) {
        vkDeviceWaitIdle(device);
        if(queries) vkDestroyQueryPool(device,queries,NULL);
        if(pool) vkDestroyCommandPool(device,pool,NULL);
        if(pipeline) vkDestroyPipeline(device,pipeline,NULL);
        if(layout) vkDestroyPipelineLayout(device,layout,NULL);
        if(shader) vkDestroyShaderModule(device,shader,NULL);
        for(int i=0;i<3;i++) {if(buffers[i].map) vkUnmapMemory(device,buffers[i].m);if(buffers[i].b) vkDestroyBuffer(device,buffers[i].b,NULL);if(buffers[i].m) vkFreeMemory(device,buffers[i].m,NULL);free(buffers[i].host);}
        vkDestroyDevice(device,NULL);
    }
    if(instance) vkDestroyInstance(instance,NULL);
    record("RESULT pass=%d\n",pass);return pass?0:1;
}
int main(void) {
    Result rc=smInitialize();if(R_FAILED(rc)) return 2;
    mkdir("sdmc:/me1",0777);
    // Preserve prior executions while keeping the requested latest-report path.
    char archive[128];
    snprintf(archive,sizeof(archive),"sdmc:/me1/probe-atomics-memtypes-%llu.log",(unsigned long long)armGetSystemTick());
    rename("sdmc:/me1/probe-atomics-memtypes.log",archive);
    logfile=fopen("sdmc:/me1/probe-atomics-memtypes.log","w");
    if(!logfile) {fsdevMountSdmc();mkdir("sdmc:/me1",0777);logfile=fopen("sdmc:/me1/probe-atomics-memtypes.log","w");}
    if(!logfile) {smExit();return 2;}
    record("T517 build=" STR(PROBE_BUILD_ID) " compiled=%s %s\n",__DATE__,__TIME__);
    int result=run();record("exit=%d; PLUS para salir\n",result);
    // OunceVK must release NVK before the console claims the display.
    consoleInit(NULL);
    printf("%s",transcript);
    if(transcript_truncated) printf("\n[Screen transcript truncated; complete report is on SD]\n");
    consoleUpdate(NULL);
    PadState pad;padConfigureInput(1,HidNpadStyleSet_NpadStandard);padInitializeDefault(&pad);
    while(applet_ready && appletMainLoop()) {padUpdate(&pad);if(padGetButtonsDown(&pad)&HidNpadButton_Plus) break;consoleUpdate(NULL);svcSleepThread(16666667);}
    fclose(logfile);consoleExit(NULL);if(applet_ready) appletExit();smExit();return result;
}
