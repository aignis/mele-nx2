/* me1-sw2 probe: Vulkan blocks 4-8 (OunceVK). Block 4 creates the instance and picks the
 * physical device; 5-7 query it; 8 owns the display (the text console is closed by the
 * driver while it runs) and measures a FIFO swapchain. */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#define VK_USE_PLATFORM_VI_NN 1
#include <vulkan/vulkan.h>
#include "probe.h"

static VkInstance g_inst;
static VkPhysicalDevice g_pd;
static int g_have_surface_ext;
static VkSurfaceKHR g_surf;
static u32 g_dev_api;

static const char *dev_type(VkPhysicalDeviceType t) {
    switch (t) {
    case VK_PHYSICAL_DEVICE_TYPE_INTEGRATED_GPU: return "integrated";
    case VK_PHYSICAL_DEVICE_TYPE_DISCRETE_GPU: return "discrete";
    case VK_PHYSICAL_DEVICE_TYPE_VIRTUAL_GPU: return "virtual";
    case VK_PHYSICAL_DEVICE_TYPE_CPU: return "cpu";
    default: return "other";
    }
}

#define VER(v) VK_API_VERSION_MAJOR(v), VK_API_VERSION_MINOR(v), VK_API_VERSION_PATCH(v)

/* ================================================================ 4 vulkan */
void blk_vulkan(void) {
    u32 ilv = 0;
    if (vkEnumerateInstanceVersion(&ilv) == VK_SUCCESS) kv("instance_version", "%u.%u.%u", VER(ilv));
    u32 nie = 0;
    vkEnumerateInstanceExtensionProperties(NULL, &nie, NULL);
    VkExtensionProperties *ie = calloc(nie ? nie : 1, sizeof *ie);
    vkEnumerateInstanceExtensionProperties(NULL, &nie, ie);
    int has_surf = 0, has_vi = 0;
    for (u32 i = 0; i < nie; i++) {
        kv("instance_ext", "%s %u", ie[i].extensionName, ie[i].specVersion);
        if (!strcmp(ie[i].extensionName, VK_KHR_SURFACE_EXTENSION_NAME)) has_surf = 1;
        if (!strcmp(ie[i].extensionName, VK_NN_VI_SURFACE_EXTENSION_NAME)) has_vi = 1;
    }
    free(ie);
    const char *exts[2] = {VK_KHR_SURFACE_EXTENSION_NAME, VK_NN_VI_SURFACE_EXTENSION_NAME};
    g_have_surface_ext = has_surf && has_vi;
    VkApplicationInfo app = {.sType = VK_STRUCTURE_TYPE_APPLICATION_INFO, .pApplicationName = "me1-probe",
                             .apiVersion = VK_API_VERSION_1_3};
    VkInstanceCreateInfo ci = {.sType = VK_STRUCTURE_TYPE_INSTANCE_CREATE_INFO, .pApplicationInfo = &app,
                               .enabledExtensionCount = g_have_surface_ext ? 2u : 0u, .ppEnabledExtensionNames = exts};
    VkResult r = vkCreateInstance(&ci, NULL, &g_inst);
    kv("vkCreateInstance", "%d", (int)r);
    if (r != VK_SUCCESS) { block_error("vkCreateInstance=%d", (int)r); summary("Vulkan NO (instancia %d)", (int)r); return; }
    /* vulkan-clear crea la superficie VI (nwindowGetDefault) ANTES de enumerar dispositivos;
     * el driver puede necesitar la ventana para exponer la GPU. */
    if (g_have_surface_ext) {
        probe_mark("VK_SURFACE_EARLY");
        VkViSurfaceCreateInfoNN sci = {.sType = VK_STRUCTURE_TYPE_VI_SURFACE_CREATE_INFO_NN, .window = nwindowGetDefault()};
        VkResult sr = vkCreateViSurfaceNN(g_inst, &sci, NULL, &g_surf);
        kv("vkCreateViSurfaceNN_early", "%d", (int)sr);
        if (sr != VK_SUCCESS) g_surf = VK_NULL_HANDLE;
    }
    probe_mark("VK_ENUM_PD");
    u32 npd = 0;
    VkResult er = vkEnumeratePhysicalDevices(g_inst, &npd, NULL);
    kv("vkEnumeratePhysicalDevices", "%d", (int)er);
    kv("physical_devices", "%u", npd);
    if (!npd) { block_error("sin dispositivos fisicos"); summary("Vulkan NO (0 dispositivos)"); return; }
    npd = 1;
    vkEnumeratePhysicalDevices(g_inst, &npd, &g_pd);

    VkPhysicalDeviceDriverProperties drv = {.sType = VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_DRIVER_PROPERTIES};
    VkPhysicalDeviceProperties2 p2 = {.sType = VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_PROPERTIES_2, .pNext = &drv};
    vkGetPhysicalDeviceProperties2(g_pd, &p2);
    VkPhysicalDeviceProperties *p = &p2.properties;
    g_dev_api = p->apiVersion;
    kv("apiVersion", "%u.%u.%u", VER(p->apiVersion));
    kv("driverVersion", "0x%x", p->driverVersion);
    kv("vendorID", "0x%x", p->vendorID);
    kv("deviceID", "0x%x", p->deviceID);
    kv("deviceName", "%s", p->deviceName);
    kv("deviceType", "%s", dev_type(p->deviceType));
    kv("driverName", "%s", drv.driverName);
    kv("driverInfo", "%s", drv.driverInfo);
    kv("driverID", "%d", (int)drv.driverID);
    summary("Vulkan SI %u.%u.%u %s", VER(p->apiVersion), p->deviceName);

    static const char *want[] = {
        "VK_KHR_dynamic_rendering", "VK_KHR_timeline_semaphore", "VK_KHR_synchronization2",
        "VK_EXT_descriptor_indexing", "VK_KHR_buffer_device_address", "VK_KHR_swapchain",
        "VK_KHR_maintenance4", "VK_EXT_host_query_reset", "VK_KHR_16bit_storage", "VK_KHR_8bit_storage",
        "VK_EXT_robustness2", "VK_KHR_shader_float_controls"};
    int found[sizeof want / sizeof want[0]] = {0};
    u32 nde = 0;
    vkEnumerateDeviceExtensionProperties(g_pd, NULL, &nde, NULL);
    VkExtensionProperties *de = calloc(nde ? nde : 1, sizeof *de);
    vkEnumerateDeviceExtensionProperties(g_pd, NULL, &nde, de);
    kv("device_ext_count", "%u", nde);
    for (u32 i = 0; i < nde; i++) {
        kv("device_ext", "%s %u", de[i].extensionName, de[i].specVersion);
        for (size_t k = 0; k < sizeof want / sizeof want[0]; k++)
            if (!strcmp(de[i].extensionName, want[k])) found[k] = 1;
    }
    free(de);
    int nmiss = 0;
    for (size_t k = 0; k < sizeof want / sizeof want[0]; k++) {
        kv("ext", "%s %s", want[k], found[k] ? "SI" : "NO (o core)");
        if (!found[k]) nmiss++;
    }
    kv("nota_ext", "en Vulkan 1.3 varias de estas son core; ver features para el veredicto real");
    summary("extensiones %u; clave ausentes como ext=%d", nde, nmiss);
}

/* ================================================================ 5 features */
void blk_features(void) {
    if (!g_pd) { block_error("sin dispositivo (bloque vulkan)"); return; }
    VkPhysicalDeviceVulkan13Features f13 = {.sType = VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_VULKAN_1_3_FEATURES};
    VkPhysicalDeviceVulkan12Features f12 = {.sType = VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_VULKAN_1_2_FEATURES, .pNext = &f13};
    VkPhysicalDeviceVulkan11Features f11 = {.sType = VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_VULKAN_1_1_FEATURES, .pNext = &f12};
    VkPhysicalDeviceFeatures2 f2 = {.sType = VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_FEATURES_2, .pNext = &f11};
    if (VK_API_VERSION_MINOR(g_dev_api) < 3) f12.pNext = NULL;
    vkGetPhysicalDeviceFeatures2(g_pd, &f2);
    VkPhysicalDeviceFeatures *f = &f2.features;
#define F(name, val) kv(name, "%s", (val) ? "SI" : "NO")
    F("dynamicRendering", f13.dynamicRendering);
    F("synchronization2", f13.synchronization2);
    F("maintenance4", f13.maintenance4);
    F("timelineSemaphore", f12.timelineSemaphore);
    F("descriptorIndexing", f12.descriptorIndexing);
    F("runtimeDescriptorArray", f12.runtimeDescriptorArray);
    F("descriptorBindingPartiallyBound", f12.descriptorBindingPartiallyBound);
    F("descriptorBindingVariableDescriptorCount", f12.descriptorBindingVariableDescriptorCount);
    F("descriptorBindingUpdateUnusedWhilePending", f12.descriptorBindingUpdateUnusedWhilePending);
    F("descriptorBindingSampledImageUpdateAfterBind", f12.descriptorBindingSampledImageUpdateAfterBind);
    F("descriptorBindingStorageBufferUpdateAfterBind", f12.descriptorBindingStorageBufferUpdateAfterBind);
    F("shaderSampledImageArrayNonUniformIndexing", f12.shaderSampledImageArrayNonUniformIndexing);
    F("bufferDeviceAddress", f12.bufferDeviceAddress);
    F("shaderInt64", f->shaderInt64);
    F("shaderInt16", f->shaderInt16);
    F("shaderInt8", f12.shaderInt8);
    F("shaderFloat16", f12.shaderFloat16);
    F("storageBuffer16BitAccess", f11.storageBuffer16BitAccess);
    F("uniformAndStorageBuffer8BitAccess", f12.uniformAndStorageBuffer8BitAccess);
    F("storageBuffer8BitAccess", f12.storageBuffer8BitAccess);
    F("multiDrawIndirect", f->multiDrawIndirect);
    F("drawIndirectFirstInstance", f->drawIndirectFirstInstance);
    F("independentBlend", f->independentBlend);
    F("dualSrcBlend", f->dualSrcBlend);
    F("logicOp", f->logicOp);
    F("fragmentStoresAndAtomics", f->fragmentStoresAndAtomics);
    F("sampleRateShading", f->sampleRateShading);
    F("imagelessFramebuffer", f12.imagelessFramebuffer);
    F("separateDepthStencilLayouts", f12.separateDepthStencilLayouts);
    F("hostQueryReset", f12.hostQueryReset);
    F("depthClamp", f->depthClamp);
    F("wideLines", f->wideLines);
    F("textureCompressionBC", f->textureCompressionBC);
    F("geometryShader", f->geometryShader);
    F("tessellationShader", f->tessellationShader);
    F("robustBufferAccess", f->robustBufferAccess);
#undef F
    summary("dynRendering=%s timeline=%s descIdx=%s BDA=%s sync2=%s", f13.dynamicRendering ? "SI" : "NO",
            f12.timelineSemaphore ? "SI" : "NO", f12.descriptorIndexing ? "SI" : "NO",
            f12.bufferDeviceAddress ? "SI" : "NO", f13.synchronization2 ? "SI" : "NO");
    summary("textureCompressionBC=%s int64=%s geom=%s tess=%s", f->textureCompressionBC ? "SI" : "NO",
            f->shaderInt64 ? "SI" : "NO", f->geometryShader ? "SI" : "NO", f->tessellationShader ? "SI" : "NO");
}

/* ================================================================ 6 limites */
void blk_limites(void) {
    if (!g_pd) { block_error("sin dispositivo (bloque vulkan)"); return; }
    VkPhysicalDeviceProperties p;
    vkGetPhysicalDeviceProperties(g_pd, &p);
    VkPhysicalDeviceLimits *l = &p.limits;
#define L(name) kv(#name, "%llu", (unsigned long long)l->name)
    L(maxImageDimension2D); L(maxImageDimension3D); L(maxFramebufferWidth); L(maxFramebufferHeight);
    L(maxColorAttachments); L(maxVertexInputAttributes); L(maxVertexInputBindings); L(maxPushConstantsSize);
    L(maxDescriptorSetSamplers); L(maxDescriptorSetUniformBuffers); L(maxDescriptorSetStorageBuffers);
    L(maxDescriptorSetSampledImages); L(maxDescriptorSetStorageImages); L(maxBoundDescriptorSets);
    L(maxPerStageDescriptorSampledImages); L(maxPerStageDescriptorSamplers); L(maxPerStageDescriptorStorageBuffers);
    L(maxStorageBufferRange); L(maxUniformBufferRange); L(maxMemoryAllocationCount); L(bufferImageGranularity);
    L(minUniformBufferOffsetAlignment); L(minStorageBufferOffsetAlignment); L(nonCoherentAtomSize);
    L(maxComputeWorkGroupInvocations); L(maxSamplerAllocationCount);
#undef L
    kv("timestampPeriod", "%f", (double)l->timestampPeriod);
    kv("maxComputeWorkGroupSize", "%u %u %u", l->maxComputeWorkGroupSize[0], l->maxComputeWorkGroupSize[1], l->maxComputeWorkGroupSize[2]);

    VkPhysicalDeviceMemoryProperties mp;
    vkGetPhysicalDeviceMemoryProperties(g_pd, &mp);
    u64 dl = 0;
    for (u32 i = 0; i < mp.memoryHeapCount; i++) {
        kv("memory_heap", "%u size=%llu flags=0x%x%s", i, (unsigned long long)mp.memoryHeaps[i].size, mp.memoryHeaps[i].flags,
           (mp.memoryHeaps[i].flags & VK_MEMORY_HEAP_DEVICE_LOCAL_BIT) ? " DEVICE_LOCAL" : "");
        if (mp.memoryHeaps[i].flags & VK_MEMORY_HEAP_DEVICE_LOCAL_BIT) dl += mp.memoryHeaps[i].size;
    }
    for (u32 i = 0; i < mp.memoryTypeCount; i++) {
        VkMemoryPropertyFlags fl = mp.memoryTypes[i].propertyFlags;
        kv("memory_type", "%u heap=%u flags=0x%x%s%s%s%s", i, mp.memoryTypes[i].heapIndex, fl,
           (fl & VK_MEMORY_PROPERTY_DEVICE_LOCAL_BIT) ? " DEVICE_LOCAL" : "",
           (fl & VK_MEMORY_PROPERTY_HOST_VISIBLE_BIT) ? " HOST_VISIBLE" : "",
           (fl & VK_MEMORY_PROPERTY_HOST_COHERENT_BIT) ? " HOST_COHERENT" : "",
           (fl & VK_MEMORY_PROPERTY_HOST_CACHED_BIT) ? " HOST_CACHED" : "");
    }
    u32 nq = 0;
    vkGetPhysicalDeviceQueueFamilyProperties(g_pd, &nq, NULL);
    VkQueueFamilyProperties qf[16];
    if (nq > 16) nq = 16;
    vkGetPhysicalDeviceQueueFamilyProperties(g_pd, &nq, qf);
    for (u32 i = 0; i < nq; i++)
        kv("queue_family", "%u count=%u%s%s%s timestampValidBits=%u", i, qf[i].queueCount,
           (qf[i].queueFlags & VK_QUEUE_GRAPHICS_BIT) ? " graphics" : "",
           (qf[i].queueFlags & VK_QUEUE_COMPUTE_BIT) ? " compute" : "",
           (qf[i].queueFlags & VK_QUEUE_TRANSFER_BIT) ? " transfer" : "", qf[i].timestampValidBits);
    summary("img2D=%u heaps=%u device_local=%llu MB colas=%u", l->maxImageDimension2D, mp.memoryHeapCount,
            (unsigned long long)(dl >> 20), nq);
}

/* ================================================================ 7 formatos */
static const struct { VkFormat f; const char *n; int bc; } k_fmts[] = {
    {VK_FORMAT_B8G8R8A8_UNORM, "B8G8R8A8_UNORM", 0}, {VK_FORMAT_B8G8R8A8_SRGB, "B8G8R8A8_SRGB", 0},
    {VK_FORMAT_R8G8B8A8_UNORM, "R8G8B8A8_UNORM", 0}, {VK_FORMAT_R8G8B8A8_SRGB, "R8G8B8A8_SRGB", 0},
    {VK_FORMAT_BC1_RGBA_UNORM_BLOCK, "BC1_UNORM", 1}, {VK_FORMAT_BC1_RGBA_SRGB_BLOCK, "BC1_SRGB", 1},
    {VK_FORMAT_BC2_UNORM_BLOCK, "BC2_UNORM", 1}, {VK_FORMAT_BC2_SRGB_BLOCK, "BC2_SRGB", 1},
    {VK_FORMAT_BC3_UNORM_BLOCK, "BC3_UNORM", 1}, {VK_FORMAT_BC3_SRGB_BLOCK, "BC3_SRGB", 1},
    {VK_FORMAT_BC4_UNORM_BLOCK, "BC4_UNORM", 1}, {VK_FORMAT_BC5_UNORM_BLOCK, "BC5_UNORM", 1},
    {VK_FORMAT_BC7_UNORM_BLOCK, "BC7_UNORM", 1}, {VK_FORMAT_BC7_SRGB_BLOCK, "BC7_SRGB", 1},
    {VK_FORMAT_D16_UNORM, "D16", 0}, {VK_FORMAT_D24_UNORM_S8_UINT, "D24S8", 0},
    {VK_FORMAT_D32_SFLOAT, "D32", 0}, {VK_FORMAT_D32_SFLOAT_S8_UINT, "D32S8", 0},
    {VK_FORMAT_R16G16B16A16_SFLOAT, "R16G16B16A16_SFLOAT", 0}, {VK_FORMAT_R16G16B16A16_UNORM, "R16G16B16A16_UNORM", 0},
    {VK_FORMAT_B10G11R11_UFLOAT_PACK32, "R11G11B10_UFLOAT", 0}, {VK_FORMAT_A2B10G10R10_UNORM_PACK32, "R10G10B10A2_UNORM", 0},
    {VK_FORMAT_R16G16_SFLOAT, "R16G16_SFLOAT", 0}, {VK_FORMAT_R16_SFLOAT, "R16_SFLOAT", 0},
    {VK_FORMAT_R8_UNORM, "R8_UNORM", 0}, {VK_FORMAT_R8G8_UNORM, "R8G8_UNORM", 0},
    {VK_FORMAT_B5G6R5_UNORM_PACK16, "B5G6R5", 0}, {VK_FORMAT_B5G5R5A1_UNORM_PACK16, "B5G5R5A1", 0},
    {VK_FORMAT_B4G4R4A4_UNORM_PACK16, "B4G4R4A4", 0}, {VK_FORMAT_R32_SFLOAT, "R32_SFLOAT", 0},
    {VK_FORMAT_R32_UINT, "R32_UINT", 0}, {VK_FORMAT_R32G32B32A32_SFLOAT, "R32G32B32A32_SFLOAT", 0},
};

static void sample_counts(const char *what, VkSampleCountFlags c) {
    kv(what, "1=%s 2=%s 4=%s 8=%s", (c & 1) ? "SI" : "NO", (c & 2) ? "SI" : "NO", (c & 4) ? "SI" : "NO", (c & 8) ? "SI" : "NO");
}

void blk_formatos(void) {
    if (!g_pd) { block_error("sin dispositivo (bloque vulkan)"); return; }
    int bc_ok = 1, bc_total = 0;
    for (size_t i = 0; i < sizeof k_fmts / sizeof k_fmts[0]; i++) {
        VkFormatProperties fp;
        vkGetPhysicalDeviceFormatProperties(g_pd, k_fmts[i].f, &fp);
        VkFormatFeatureFlags o = fp.optimalTilingFeatures;
        kv("formato", "%s sampled=%s color=%s depth=%s storage=%s blit_src=%s blit_dst=%s optimal=0x%x",
           k_fmts[i].n, (o & VK_FORMAT_FEATURE_SAMPLED_IMAGE_BIT) ? "SI" : "NO",
           (o & VK_FORMAT_FEATURE_COLOR_ATTACHMENT_BIT) ? "SI" : "NO",
           (o & VK_FORMAT_FEATURE_DEPTH_STENCIL_ATTACHMENT_BIT) ? "SI" : "NO",
           (o & VK_FORMAT_FEATURE_STORAGE_IMAGE_BIT) ? "SI" : "NO", (o & VK_FORMAT_FEATURE_BLIT_SRC_BIT) ? "SI" : "NO",
           (o & VK_FORMAT_FEATURE_BLIT_DST_BIT) ? "SI" : "NO", o);
        if (k_fmts[i].bc) { bc_total++; if (!(o & VK_FORMAT_FEATURE_SAMPLED_IMAGE_BIT)) bc_ok = 0; }
    }
    kv("bcn_muestreable", "%s", bc_ok ? "SI (no hace falta transcodificar)" : "NO (hay que transcodificar BCn)");
    VkPhysicalDeviceProperties p;
    vkGetPhysicalDeviceProperties(g_pd, &p);
    sample_counts("msaa_color", p.limits.framebufferColorSampleCounts);
    sample_counts("msaa_depth", p.limits.framebufferDepthSampleCounts);
    sample_counts("msaa_sampled_color", p.limits.sampledImageColorSampleCounts);
    summary("BCn (%d formatos) muestreable=%s", bc_total, bc_ok ? "SI" : "NO");
}

/* ================================================================ 8 presentacion */
void blk_presentacion(void) {
    s32 dw = 0, dh = 0;
    Result rc = appletGetDefaultDisplayResolution(&dw, &dh);
    if (R_SUCCEEDED(rc)) kv("default_display_resolution", "%dx%d", dw, dh);
    else kv_rc("default_display_resolution_rc", rc);
    kv("operation_mode", "%s", appletGetOperationMode() == AppletOperationMode_Console ? "dock" : "handheld");
    if (!g_pd || !g_have_surface_ext) { block_error("sin instancia con VK_NN_vi_surface"); summary("swapchain NO"); return; }

    VkSurfaceKHR surf = g_surf;
    VkResult r = surf ? VK_SUCCESS : VK_ERROR_INITIALIZATION_FAILED;
    probe_mark("PRES_SURFACE");
    if (!surf) {
        VkViSurfaceCreateInfoNN sci = {.sType = VK_STRUCTURE_TYPE_VI_SURFACE_CREATE_INFO_NN, .window = nwindowGetDefault()};
        r = vkCreateViSurfaceNN(g_inst, &sci, NULL, &surf);
        g_surf = surf;
    }
    kv("vkCreateViSurfaceNN", "%d", (int)r);
    if (r != VK_SUCCESS) { block_error("vkCreateViSurfaceNN=%d", (int)r); summary("superficie NO"); return; }
    VkSurfaceCapabilitiesKHR caps;
    vkGetPhysicalDeviceSurfaceCapabilitiesKHR(g_pd, surf, &caps);
    kv("surface_extent", "%ux%u", caps.currentExtent.width, caps.currentExtent.height);
    kv("minImageCount", "%u", caps.minImageCount);
    kv("maxImageCount", "%u", caps.maxImageCount);
    u32 nf = 0;
    vkGetPhysicalDeviceSurfaceFormatsKHR(g_pd, surf, &nf, NULL);
    VkSurfaceFormatKHR sf[32];
    if (nf > 32) nf = 32;
    vkGetPhysicalDeviceSurfaceFormatsKHR(g_pd, surf, &nf, sf);
    for (u32 i = 0; i < nf; i++) kv("surface_format", "format=%d colorspace=%d", (int)sf[i].format, (int)sf[i].colorSpace);
    u32 nm = 0;
    vkGetPhysicalDeviceSurfacePresentModesKHR(g_pd, surf, &nm, NULL);
    VkPresentModeKHR pm[8];
    if (nm > 8) nm = 8;
    vkGetPhysicalDeviceSurfacePresentModesKHR(g_pd, surf, &nm, pm);
    for (u32 i = 0; i < nm; i++) kv("present_mode", "%d%s", (int)pm[i], pm[i] == VK_PRESENT_MODE_FIFO_KHR ? " FIFO" :
        pm[i] == VK_PRESENT_MODE_IMMEDIATE_KHR ? " IMMEDIATE" : pm[i] == VK_PRESENT_MODE_MAILBOX_KHR ? " MAILBOX" : "");
    out_checkpoint();

    /* device + FIFO swapchain, clear and present N frames, time them */
    u32 nq = 0, qfam = 0;
    vkGetPhysicalDeviceQueueFamilyProperties(g_pd, &nq, NULL);
    VkQueueFamilyProperties qf[16];
    if (nq > 16) nq = 16;
    vkGetPhysicalDeviceQueueFamilyProperties(g_pd, &nq, qf);
    for (u32 i = 0; i < nq; i++) {
        VkBool32 sup = VK_FALSE;
        vkGetPhysicalDeviceSurfaceSupportKHR(g_pd, i, surf, &sup);
        if ((qf[i].queueFlags & VK_QUEUE_GRAPHICS_BIT) && sup) { qfam = i; break; }
    }
    float prio = 1.0f;
    VkDeviceQueueCreateInfo qci = {.sType = VK_STRUCTURE_TYPE_DEVICE_QUEUE_CREATE_INFO, .queueFamilyIndex = qfam,
                                   .queueCount = 1, .pQueuePriorities = &prio};
    const char *dext[] = {VK_KHR_SWAPCHAIN_EXTENSION_NAME};
    VkDeviceCreateInfo dci = {.sType = VK_STRUCTURE_TYPE_DEVICE_CREATE_INFO, .queueCreateInfoCount = 1, .pQueueCreateInfos = &qci,
                              .enabledExtensionCount = 1, .ppEnabledExtensionNames = dext};
    probe_mark("PRES_DEVICE");
    VkDevice dev;
    r = vkCreateDevice(g_pd, &dci, NULL, &dev);
    kv("vkCreateDevice", "%d", (int)r);
    if (r != VK_SUCCESS) { vkDestroySurfaceKHR(g_inst, surf, NULL); block_error("vkCreateDevice=%d", (int)r); return; }
    VkQueue q;
    vkGetDeviceQueue(dev, qfam, 0, &q);
    VkSwapchainCreateInfoKHR sw = {
        .sType = VK_STRUCTURE_TYPE_SWAPCHAIN_CREATE_INFO_KHR, .surface = surf,
        .minImageCount = caps.minImageCount < 2 ? 2 : caps.minImageCount, .imageFormat = sf[0].format,
        .imageColorSpace = sf[0].colorSpace, .imageExtent = caps.currentExtent, .imageArrayLayers = 1,
        .imageUsage = VK_IMAGE_USAGE_COLOR_ATTACHMENT_BIT | VK_IMAGE_USAGE_TRANSFER_DST_BIT,
        .imageSharingMode = VK_SHARING_MODE_EXCLUSIVE, .preTransform = caps.currentTransform,
        .compositeAlpha = VK_COMPOSITE_ALPHA_OPAQUE_BIT_KHR, .presentMode = VK_PRESENT_MODE_FIFO_KHR, .clipped = VK_TRUE};
    probe_mark("PRES_SWAPCHAIN");
    VkSwapchainKHR swc;
    r = vkCreateSwapchainKHR(dev, &sw, NULL, &swc);
    kv("vkCreateSwapchainKHR", "%d", (int)r);
    if (r != VK_SUCCESS) {
        vkDestroyDevice(dev, NULL); vkDestroySurfaceKHR(g_inst, surf, NULL);
        block_error("vkCreateSwapchainKHR=%d", (int)r); summary("swapchain NO"); return;
    }
    u32 ni = 0;
    vkGetSwapchainImagesKHR(dev, swc, &ni, NULL);
    VkImage imgs[8];
    if (ni > 8) ni = 8;
    vkGetSwapchainImagesKHR(dev, swc, &ni, imgs);
    kv("swapchain_images", "%u", ni);
    VkCommandPoolCreateInfo pci = {.sType = VK_STRUCTURE_TYPE_COMMAND_POOL_CREATE_INFO,
                                   .flags = VK_COMMAND_POOL_CREATE_RESET_COMMAND_BUFFER_BIT, .queueFamilyIndex = qfam};
    VkCommandPool pool;
    vkCreateCommandPool(dev, &pci, NULL, &pool);
    VkCommandBufferAllocateInfo cai = {.sType = VK_STRUCTURE_TYPE_COMMAND_BUFFER_ALLOCATE_INFO, .commandPool = pool,
                                       .level = VK_COMMAND_BUFFER_LEVEL_PRIMARY, .commandBufferCount = 1};
    VkCommandBuffer cmd;
    vkAllocateCommandBuffers(dev, &cai, &cmd);
    VkSemaphoreCreateInfo semi = {.sType = VK_STRUCTURE_TYPE_SEMAPHORE_CREATE_INFO};
    VkSemaphore acq, done;
    vkCreateSemaphore(dev, &semi, NULL, &acq);
    vkCreateSemaphore(dev, &semi, NULL, &done);
    VkFenceCreateInfo fci = {.sType = VK_STRUCTURE_TYPE_FENCE_CREATE_INFO};
    VkFence fence;
    vkCreateFence(dev, &fci, NULL, &fence);

    probe_mark("PRES_FRAMES");
    int frames = g_ini.seconds * 60, presented = 0;
    if (frames > 600) frames = 600;
    u64 t0 = 0;
    for (int fr = 0; fr < frames; fr++) {
        u32 idx;
        r = vkAcquireNextImageKHR(dev, swc, 2000000000ull, acq, VK_NULL_HANDLE, &idx);
        if (r != VK_SUCCESS && r != VK_SUBOPTIMAL_KHR) { kv("acquire_error", "%d frame=%d", (int)r, fr); break; }
        VkCommandBufferBeginInfo bi = {.sType = VK_STRUCTURE_TYPE_COMMAND_BUFFER_BEGIN_INFO,
                                       .flags = VK_COMMAND_BUFFER_USAGE_ONE_TIME_SUBMIT_BIT};
        vkResetCommandBuffer(cmd, 0);
        vkBeginCommandBuffer(cmd, &bi);
        VkImageSubresourceRange rng = {VK_IMAGE_ASPECT_COLOR_BIT, 0, 1, 0, 1};
        VkImageMemoryBarrier b1 = {.sType = VK_STRUCTURE_TYPE_IMAGE_MEMORY_BARRIER, .dstAccessMask = VK_ACCESS_TRANSFER_WRITE_BIT,
                                   .oldLayout = VK_IMAGE_LAYOUT_UNDEFINED, .newLayout = VK_IMAGE_LAYOUT_TRANSFER_DST_OPTIMAL,
                                   .srcQueueFamilyIndex = VK_QUEUE_FAMILY_IGNORED, .dstQueueFamilyIndex = VK_QUEUE_FAMILY_IGNORED,
                                   .image = imgs[idx], .subresourceRange = rng};
        vkCmdPipelineBarrier(cmd, VK_PIPELINE_STAGE_TOP_OF_PIPE_BIT, VK_PIPELINE_STAGE_TRANSFER_BIT, 0, 0, NULL, 0, NULL, 1, &b1);
        float g = (float)(fr % 60) / 60.0f;
        VkClearColorValue cc = {.float32 = {0.0f, g, 0.3f, 1.0f}};
        vkCmdClearColorImage(cmd, imgs[idx], VK_IMAGE_LAYOUT_TRANSFER_DST_OPTIMAL, &cc, 1, &rng);
        VkImageMemoryBarrier b2 = b1;
        b2.srcAccessMask = VK_ACCESS_TRANSFER_WRITE_BIT; b2.dstAccessMask = 0;
        b2.oldLayout = VK_IMAGE_LAYOUT_TRANSFER_DST_OPTIMAL; b2.newLayout = VK_IMAGE_LAYOUT_PRESENT_SRC_KHR;
        vkCmdPipelineBarrier(cmd, VK_PIPELINE_STAGE_TRANSFER_BIT, VK_PIPELINE_STAGE_BOTTOM_OF_PIPE_BIT, 0, 0, NULL, 0, NULL, 1, &b2);
        vkEndCommandBuffer(cmd);
        VkPipelineStageFlags ws = VK_PIPELINE_STAGE_TRANSFER_BIT;
        VkSubmitInfo si = {.sType = VK_STRUCTURE_TYPE_SUBMIT_INFO, .waitSemaphoreCount = 1, .pWaitSemaphores = &acq,
                           .pWaitDstStageMask = &ws, .commandBufferCount = 1, .pCommandBuffers = &cmd,
                           .signalSemaphoreCount = 1, .pSignalSemaphores = &done};
        vkQueueSubmit(q, 1, &si, fence);
        VkPresentInfoKHR pi = {.sType = VK_STRUCTURE_TYPE_PRESENT_INFO_KHR, .waitSemaphoreCount = 1, .pWaitSemaphores = &done,
                               .swapchainCount = 1, .pSwapchains = &swc, .pImageIndices = &idx};
        r = vkQueuePresentKHR(q, &pi);
        vkWaitForFences(dev, 1, &fence, VK_TRUE, 2000000000ull);
        vkResetFences(dev, 1, &fence);
        if (r != VK_SUCCESS && r != VK_SUBOPTIMAL_KHR) { kv("present_error", "%d frame=%d", (int)r, fr); break; }
        if (fr == 10) t0 = now_ns();   /* skip warm-up */
        if (fr >= 10) presented++;
    }
    u64 dt = t0 ? now_ns() - t0 : 0;
    double hz = (dt && presented > 1) ? (double)(presented - 1) / ((double)dt / 1e9) : 0;
    kv("flips_medidos", "%d ms=%llu hz_medido=%.2f", presented, (unsigned long long)(dt / 1000000ull), hz);
    kv("flip_espera_vsync", "%s", (hz > 0 && hz < 75) ? "SI (FIFO limitado por refresco)" : "NO_O_DESCONOCIDO");
    summary("%ux%u %s, FIFO %.1f Hz medidos", caps.currentExtent.width, caps.currentExtent.height,
            appletGetOperationMode() == AppletOperationMode_Console ? "dock" : "handheld", hz);
    probe_mark("PRES_TEARDOWN");
    vkDeviceWaitIdle(dev);
    vkDestroyFence(dev, fence, NULL);
    vkDestroySemaphore(dev, done, NULL);
    vkDestroySemaphore(dev, acq, NULL);
    vkDestroyCommandPool(dev, pool, NULL);
    vkDestroySwapchainKHR(dev, swc, NULL);
    vkDestroyDevice(dev, NULL);
    probe_mark("PRES_DESTROY_SURFACE");
    vkDestroySurfaceKHR(g_inst, surf, NULL);
    g_surf = VK_NULL_HANDLE;
    probe_mark("PRES_DONE");
    vkDestroyInstance(g_inst, NULL);
    g_inst = VK_NULL_HANDLE;
}
