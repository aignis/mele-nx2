// SPDX-License-Identifier: MIT
#include <switch.h>
#define VK_USE_PLATFORM_VI_NN 1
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
#include <math.h>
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
    int n=snprintf(text,sizeof(text),"present-modes-probe %s error=%ld\n",operation,code);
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


#define FRAMES 600
#define WARMUP 30
#define MAX_IMAGES 16
#define SLOTS 2
static double milliseconds(u64 ticks) { return (double)ticks*1000.0/armGetSystemTickFreq(); }
static const char *mode_name(VkPresentModeKHR m) {
    switch(m) {
    case VK_PRESENT_MODE_FIFO_KHR: return "FIFO";
    case VK_PRESENT_MODE_MAILBOX_KHR: return "MAILBOX";
    case VK_PRESENT_MODE_IMMEDIATE_KHR: return "IMMEDIATE";
    case VK_PRESENT_MODE_FIFO_RELAXED_KHR: return "FIFO_RELAXED";
    default: return "OTHER";
    }
}
static int compare_double(const void *a,const void *b) {
    double x=*(const double*)a,y=*(const double*)b; return (x>y)-(x<y);
}
static void summarize(const char *mode,const char *metric,const double *samples) {
    double sorted[FRAMES]; unsigned bins[101]={0};
    memcpy(sorted,samples,sizeof(sorted)); qsort(sorted,FRAMES,sizeof(double),compare_double);
    for(unsigned i=0;i<FRAMES;i++) { unsigned bin=samples[i]>=100?100:(unsigned)samples[i]; bins[bin]++; }
    record("SUMMARY mode=%s metric=%s samples=%d median_ms=%.6f p95_ms=%.6f min_ms=%.6f max_ms=%.6f\n",
        mode,metric,FRAMES,(sorted[299]+sorted[300])/2,sorted[569],sorted[0],sorted[599]);
    for(unsigned i=0;i<=100;i++) if(bins[i]) record("HIST mode=%s metric=%s lo_ms=%u hi_ms=%s count=%u\n",mode,metric,i,i==100?"inf":"lo+1",bins[i]);
}
static int test_mode(VkDevice device,VkQueue queue,uint32_t family,VkSurfaceKHR surface,
                     const VkSurfaceCapabilitiesKHR *caps,VkSurfaceFormatKHR format,VkPresentModeKHR mode) {
    int pass=0; VkSwapchainKHR swap=0; VkCommandPool pool=0; VkRenderPass render=0;
    VkImageView views[MAX_IMAGES]={0}; VkFramebuffer fb[MAX_IMAGES]={0};
    VkSemaphore acquired[SLOTS]={0},ready[MAX_IMAGES]={0}; VkFence fences[SLOTS]={0};
    VkImage images[MAX_IMAGES]; VkCommandBuffer cmds[SLOTS]; uint32_t count=0;
    double intervals[FRAMES],present_ms[FRAMES],acquire_ms[FRAMES];
    uint32_t requested=caps->minImageCount<3?3:caps->minImageCount;
    if(caps->maxImageCount && requested>caps->maxImageCount) requested=caps->maxImageCount;
    VkExtent2D extent=caps->currentExtent;
    if(extent.width==UINT32_MAX) {
        extent=(VkExtent2D){1280,720};
        if(extent.width<caps->minImageExtent.width) extent.width=caps->minImageExtent.width;
        if(extent.height<caps->minImageExtent.height) extent.height=caps->minImageExtent.height;
        if(extent.width>caps->maxImageExtent.width) extent.width=caps->maxImageExtent.width;
        if(extent.height>caps->maxImageExtent.height) extent.height=caps->maxImageExtent.height;
    }
    VkCompositeAlphaFlagBitsKHR alpha=VK_COMPOSITE_ALPHA_OPAQUE_BIT_KHR;
    if(!(caps->supportedCompositeAlpha&alpha)) alpha=(VkCompositeAlphaFlagBitsKHR)(caps->supportedCompositeAlpha&(~caps->supportedCompositeAlpha+1));
    VkSwapchainCreateInfoKHR sw={.sType=VK_STRUCTURE_TYPE_SWAPCHAIN_CREATE_INFO_KHR,.surface=surface,
        .minImageCount=requested,.imageFormat=format.format,.imageColorSpace=format.colorSpace,.imageExtent=extent,
        .imageArrayLayers=1,.imageUsage=VK_IMAGE_USAGE_COLOR_ATTACHMENT_BIT,.imageSharingMode=VK_SHARING_MODE_EXCLUSIVE,
        .preTransform=caps->currentTransform,.compositeAlpha=alpha,.presentMode=mode,.clipped=VK_TRUE};
    record("BEGIN mode=%s id=%d requested_images=%u extent=%ux%u Normal slots=%d warmup=%d measured_intervals=%d\n",mode_name(mode),mode,requested,extent.width,extent.height,SLOTS,WARMUP,FRAMES);
    CHECK(vkCreateSwapchainKHR(device,&sw,NULL,&swap));
    CHECK(vkGetSwapchainImagesKHR(device,swap,&count,NULL));
    if(!count || count>MAX_IMAGES) {record("invalid image count=%u\n",count);count=0;goto done;}
    CHECK(vkGetSwapchainImagesKHR(device,swap,&count,images)); record("swapchain_images=%u\n",count);
    VkAttachmentDescription attachment={.format=format.format,.samples=VK_SAMPLE_COUNT_1_BIT,.loadOp=VK_ATTACHMENT_LOAD_OP_CLEAR,
        .storeOp=VK_ATTACHMENT_STORE_OP_STORE,.stencilLoadOp=VK_ATTACHMENT_LOAD_OP_DONT_CARE,.stencilStoreOp=VK_ATTACHMENT_STORE_OP_DONT_CARE,
        .initialLayout=VK_IMAGE_LAYOUT_UNDEFINED,.finalLayout=VK_IMAGE_LAYOUT_PRESENT_SRC_KHR};
    VkAttachmentReference ref={0,VK_IMAGE_LAYOUT_COLOR_ATTACHMENT_OPTIMAL};
    VkSubpassDescription sub={.pipelineBindPoint=VK_PIPELINE_BIND_POINT_GRAPHICS,.colorAttachmentCount=1,.pColorAttachments=&ref};
    VkSubpassDependency dependency={.srcSubpass=VK_SUBPASS_EXTERNAL,.dstSubpass=0,
        .srcStageMask=VK_PIPELINE_STAGE_COLOR_ATTACHMENT_OUTPUT_BIT,.dstStageMask=VK_PIPELINE_STAGE_COLOR_ATTACHMENT_OUTPUT_BIT,
        .dstAccessMask=VK_ACCESS_COLOR_ATTACHMENT_WRITE_BIT};
    VkRenderPassCreateInfo ri={.sType=VK_STRUCTURE_TYPE_RENDER_PASS_CREATE_INFO,.attachmentCount=1,.pAttachments=&attachment,.subpassCount=1,.pSubpasses=&sub,.dependencyCount=1,.pDependencies=&dependency};
    CHECK(vkCreateRenderPass(device,&ri,NULL,&render));
    VkSemaphoreCreateInfo semi={.sType=VK_STRUCTURE_TYPE_SEMAPHORE_CREATE_INFO};
    for(uint32_t i=0;i<count;i++) {
        VkImageViewCreateInfo vi={.sType=VK_STRUCTURE_TYPE_IMAGE_VIEW_CREATE_INFO,.image=images[i],.viewType=VK_IMAGE_VIEW_TYPE_2D,.format=format.format,
            .subresourceRange={VK_IMAGE_ASPECT_COLOR_BIT,0,1,0,1}};
        CHECK(vkCreateImageView(device,&vi,NULL,&views[i]));
        VkFramebufferCreateInfo fi={.sType=VK_STRUCTURE_TYPE_FRAMEBUFFER_CREATE_INFO,.renderPass=render,.attachmentCount=1,.pAttachments=&views[i],.width=extent.width,.height=extent.height,.layers=1};
        CHECK(vkCreateFramebuffer(device,&fi,NULL,&fb[i])); CHECK(vkCreateSemaphore(device,&semi,NULL,&ready[i]));
    }
    VkCommandPoolCreateInfo pci={.sType=VK_STRUCTURE_TYPE_COMMAND_POOL_CREATE_INFO,.flags=VK_COMMAND_POOL_CREATE_RESET_COMMAND_BUFFER_BIT,.queueFamilyIndex=family};
    CHECK(vkCreateCommandPool(device,&pci,NULL,&pool));
    VkCommandBufferAllocateInfo ca={.sType=VK_STRUCTURE_TYPE_COMMAND_BUFFER_ALLOCATE_INFO,.commandPool=pool,.level=VK_COMMAND_BUFFER_LEVEL_PRIMARY,.commandBufferCount=SLOTS};
    CHECK(vkAllocateCommandBuffers(device,&ca,cmds));
    VkFenceCreateInfo fci={.sType=VK_STRUCTURE_TYPE_FENCE_CREATE_INFO,.flags=VK_FENCE_CREATE_SIGNALED_BIT};
    for(unsigned i=0;i<SLOTS;i++) {CHECK(vkCreateSemaphore(device,&semi,NULL,&acquired[i]));CHECK(vkCreateFence(device,&fci,NULL,&fences[i]));}
    clocks("before_frames");
    u64 last=0; unsigned suboptimal=0;
    // No logging, sleeping, fsync or queue-idle inside the measured loop.
    // Fence waits only protect reuse of two command/acquire slots. Render-finished
    // semaphores belong to swapchain images, not slots (presentation lifetime).
    for(unsigned frame=0;frame<WARMUP+FRAMES+1;frame++) {
        unsigned slot=frame%SLOTS; uint32_t image;
        VkResult r=vkWaitForFences(device,1,&fences[slot],VK_TRUE,2000000000ull);
        if(r!=VK_SUCCESS) {record("fence error=%d frame=%u\n",r,frame);goto done;}
        u64 a=armGetSystemTick();
        r=vkAcquireNextImageKHR(device,swap,2000000000ull,acquired[slot],0,&image);
        u64 b=armGetSystemTick();
        if(r!=VK_SUCCESS && r!=VK_SUBOPTIMAL_KHR) {record("acquire error=%d frame=%u\n",r,frame);goto done;}
        if(r==VK_SUBOPTIMAL_KHR) suboptimal++;
        if(image>=count) goto done;
        // Avoid CHECK here: it synchronously logs each call to SD.
#define FRAME_CHECK(call) do {r=(call);if(r!=VK_SUCCESS){record("%s error=%d frame=%u\n",#call,r,frame);goto done;}} while(0)
        FRAME_CHECK(vkResetFences(device,1,&fences[slot]));
        FRAME_CHECK(vkResetCommandBuffer(cmds[slot],0));
        VkCommandBufferBeginInfo begin={.sType=VK_STRUCTURE_TYPE_COMMAND_BUFFER_BEGIN_INFO,.flags=VK_COMMAND_BUFFER_USAGE_ONE_TIME_SUBMIT_BIT};
        FRAME_CHECK(vkBeginCommandBuffer(cmds[slot],&begin));
        VkClearValue background={.color={.float32={0.04f,0.06f,0.12f,1}}};
        VkRenderPassBeginInfo rp={.sType=VK_STRUCTURE_TYPE_RENDER_PASS_BEGIN_INFO,.renderPass=render,.framebuffer=fb[image],.renderArea={{0,0},extent},.clearValueCount=1,.pClearValues=&background};
        vkCmdBeginRenderPass(cmds[slot],&rp,VK_SUBPASS_CONTENTS_INLINE);
        // Moving full-height bar makes a tear visible; hue identifies present mode.
        VkClearAttachment bar={.aspectMask=VK_IMAGE_ASPECT_COLOR_BIT,.colorAttachment=0,.clearValue={.color={.float32={mode==VK_PRESENT_MODE_FIFO_RELAXED_KHR?0.2f:0.9f,mode==VK_PRESENT_MODE_IMMEDIATE_KHR?0.2f:0.6f,mode==VK_PRESENT_MODE_FIFO_RELAXED_KHR?0.9f:0.2f,1}}}};
        uint32_t width=extent.width/12; if(!width) width=1;
        VkClearRect rect={.rect={{(int32_t)((frame*13)%(extent.width-width+1)),0},{width,extent.height}},.baseArrayLayer=0,.layerCount=1};
        vkCmdClearAttachments(cmds[slot],1,&bar,1,&rect);
        vkCmdEndRenderPass(cmds[slot]); FRAME_CHECK(vkEndCommandBuffer(cmds[slot]));
        VkPipelineStageFlags stage=VK_PIPELINE_STAGE_COLOR_ATTACHMENT_OUTPUT_BIT;
        VkSubmitInfo submit={.sType=VK_STRUCTURE_TYPE_SUBMIT_INFO,.waitSemaphoreCount=1,.pWaitSemaphores=&acquired[slot],.pWaitDstStageMask=&stage,
            .commandBufferCount=1,.pCommandBuffers=&cmds[slot],.signalSemaphoreCount=1,.pSignalSemaphores=&ready[image]};
        FRAME_CHECK(vkQueueSubmit(queue,1,&submit,fences[slot]));
        VkPresentInfoKHR pi={.sType=VK_STRUCTURE_TYPE_PRESENT_INFO_KHR,.waitSemaphoreCount=1,.pWaitSemaphores=&ready[image],.swapchainCount=1,.pSwapchains=&swap,.pImageIndices=&image};
        u64 start=armGetSystemTick(); r=vkQueuePresentKHR(queue,&pi);u64 end=armGetSystemTick();
        if(r!=VK_SUCCESS && r!=VK_SUBOPTIMAL_KHR) {record("present error=%d frame=%u\n",r,frame);goto done;}
        if(r==VK_SUBOPTIMAL_KHR) suboptimal++;
        if(frame>WARMUP) {unsigned n=frame-WARMUP-1;intervals[n]=milliseconds(end-last);present_ms[n]=milliseconds(end-start);acquire_ms[n]=milliseconds(b-a);}
        last=end;
#undef FRAME_CHECK
    }
    CHECK(vkDeviceWaitIdle(device)); clocks("after_frames");
    record("END mode=%s suboptimal=%u tearing=visual_observation_required interval=host_present_return_not_scanout\n",mode_name(mode),suboptimal);
    summarize(mode_name(mode),"present_interval",intervals);summarize(mode_name(mode),"present_call",present_ms);summarize(mode_name(mode),"acquire_call",acquire_ms);
    for(unsigned i=0;i<FRAMES;i++) record("SAMPLE mode=%s frame=%u interval_ms=%.6f present_ms=%.6f acquire_ms=%.6f\n",mode_name(mode),i,intervals[i],present_ms[i],acquire_ms[i]);
    pass=1;
done:
    vkDeviceWaitIdle(device);
    for(unsigned i=0;i<SLOTS;i++){if(fences[i])vkDestroyFence(device,fences[i],NULL);if(acquired[i])vkDestroySemaphore(device,acquired[i],NULL);}
    if(pool) vkDestroyCommandPool(device,pool,NULL);
    for(unsigned i=0;i<count;i++){if(ready[i])vkDestroySemaphore(device,ready[i],NULL);if(fb[i])vkDestroyFramebuffer(device,fb[i],NULL);if(views[i])vkDestroyImageView(device,views[i],NULL);}
    if(render) vkDestroyRenderPass(device,render,NULL);
    if(swap) vkDestroySwapchainKHR(device,swap,NULL);
    return pass;
}
static int run(void) {
    int pass=0; VkInstance instance=0;VkSurfaceKHR surface=0;VkDevice device=0;
    Result rc=appletInitialize();record("appletInitialize rc=0x%x\n",rc);if(R_FAILED(rc))goto done;applet_ready=1;
    rc=appletSetCpuBoostMode(ApmCpuBoostMode_Normal);record("Normal rc=0x%x\n",rc);if(R_FAILED(rc))goto done;
    const char *ie[]={VK_KHR_SURFACE_EXTENSION_NAME,VK_NN_VI_SURFACE_EXTENSION_NAME};
    VkApplicationInfo app={.sType=VK_STRUCTURE_TYPE_APPLICATION_INFO,.pApplicationName="present-modes-T522",.apiVersion=VK_API_VERSION_1_1};
    VkInstanceCreateInfo ici={.sType=VK_STRUCTURE_TYPE_INSTANCE_CREATE_INFO,.pApplicationInfo=&app,.enabledExtensionCount=2,.ppEnabledExtensionNames=ie};
    CHECK(vkCreateInstance(&ici,NULL,&instance));
    VkViSurfaceCreateInfoNN sci={.sType=VK_STRUCTURE_TYPE_VI_SURFACE_CREATE_INFO_NN,.window=nwindowGetDefault()};
    CHECK(vkCreateViSurfaceNN(instance,&sci,NULL,&surface));
    VkPhysicalDevice gpu[8];uint32_t n=8;CHECK(vkEnumeratePhysicalDevices(instance,&n,gpu));if(!n)goto done;
    VkPhysicalDeviceProperties props;vkGetPhysicalDeviceProperties(gpu[0],&props);record("GPU=%s driver=%u operation_mode=%d\n",props.deviceName,props.driverVersion,appletGetOperationMode());
    VkSurfaceCapabilitiesKHR caps;CHECK(vkGetPhysicalDeviceSurfaceCapabilitiesKHR(gpu[0],surface,&caps));
    record("minImageCount=%u maxImageCount=%u (0=unbounded) extent=%ux%u usage=0x%x\n",caps.minImageCount,caps.maxImageCount,caps.currentExtent.width,caps.currentExtent.height,caps.supportedUsageFlags);
    if(!(caps.supportedUsageFlags&VK_IMAGE_USAGE_COLOR_ATTACHMENT_BIT))goto done;
    VkSurfaceFormatKHR formats[64];n=64;CHECK(vkGetPhysicalDeviceSurfaceFormatsKHR(gpu[0],surface,&n,formats));if(!n)goto done;
    for(unsigned i=0;i<n;i++)record("surface_format format=%d colorspace=%d\n",formats[i].format,formats[i].colorSpace);
    VkSurfaceFormatKHR chosen=formats[0];if(chosen.format==VK_FORMAT_UNDEFINED)chosen.format=VK_FORMAT_B8G8R8A8_UNORM;
    VkPresentModeKHR modes[64];n=64;CHECK(vkGetPhysicalDeviceSurfacePresentModesKHR(gpu[0],surface,&n,modes));if(!n)goto done;
    for(unsigned i=0;i<n;i++)record("present_mode id=%d name=%s\n",modes[i],mode_name(modes[i]));
    for(int m=0;m<4;m++){int found=0;for(unsigned i=0;i<n;i++)if(modes[i]==(VkPresentModeKHR)m)found=1;record("supported name=%s available=%d\n",mode_name((VkPresentModeKHR)m),found);}
    VkQueueFamilyProperties families[64];uint32_t nq=64;vkGetPhysicalDeviceQueueFamilyProperties(gpu[0],&nq,families);
    uint32_t family=UINT32_MAX;
    for(unsigned i=0;i<nq;i++){VkBool32 supported=0;CHECK(vkGetPhysicalDeviceSurfaceSupportKHR(gpu[0],i,surface,&supported));if(supported && families[i].queueCount && (families[i].queueFlags&VK_QUEUE_GRAPHICS_BIT)){family=i;break;}}
    if(family==UINT32_MAX)goto done;
    float priority=1;VkDeviceQueueCreateInfo qi={.sType=VK_STRUCTURE_TYPE_DEVICE_QUEUE_CREATE_INFO,.queueFamilyIndex=family,.queueCount=1,.pQueuePriorities=&priority};
    const char *de[]={VK_KHR_SWAPCHAIN_EXTENSION_NAME};
    VkDeviceCreateInfo di={.sType=VK_STRUCTURE_TYPE_DEVICE_CREATE_INFO,.queueCreateInfoCount=1,.pQueueCreateInfos=&qi,.enabledExtensionCount=1,.ppEnabledExtensionNames=de};
    CHECK(vkCreateDevice(gpu[0],&di,NULL,&device));VkQueue queue;vkGetDeviceQueue(device,family,0,&queue);
    record("timing=CPU_ticks present_returns not_actual_scanout; no_software_cap=1 no_per_frame_SD_IO=1 visual=moving_bar\n");
    for(unsigned i=0;i<n;i++)if(!test_mode(device,queue,family,surface,&caps,chosen,modes[i]))goto done;
    pass=1;
done:
    if(device)vkDestroyDevice(device,NULL);
    if(surface)vkDestroySurfaceKHR(instance,surface,NULL);
    if(instance)vkDestroyInstance(instance,NULL);
    if(applet_ready)record("restore Normal rc=0x%x\n",appletSetCpuBoostMode(ApmCpuBoostMode_Normal));
    record("RESULT pass=%d\n",pass);return pass?0:1;
}

int main(void) {
    Result rc=smInitialize();if(R_FAILED(rc)) return 2;
    mkdir("sdmc:/me1",0777);
    // Preserve prior executions while keeping the requested latest-report path.
    char archive[128];
    snprintf(archive,sizeof(archive),"sdmc:/me1/probe-present-modes-%llu.log",(unsigned long long)armGetSystemTick());
    rename("sdmc:/me1/probe-present-modes.log",archive);
    logfile=fopen("sdmc:/me1/probe-present-modes.log","w");
    if(!logfile) {fsdevMountSdmc();mkdir("sdmc:/me1",0777);logfile=fopen("sdmc:/me1/probe-present-modes.log","w");}
    if(!logfile) {smExit();return 2;}
    record("T522 build=" STR(PROBE_BUILD_ID) " compiled=%s %s\n",__DATE__,__TIME__);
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
