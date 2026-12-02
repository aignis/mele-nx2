/* Read-only, headless Vulkan capability probe. Does not create a device/surface. */
#include <vulkan/vulkan.h>
#include <inttypes.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

typedef struct { const char *name; VkFormat format; } FormatSpec;
static const FormatSpec formats[] = {
    {"VK_FORMAT_R8G8B8A8_UNORM", VK_FORMAT_R8G8B8A8_UNORM},
    {"VK_FORMAT_BC1_RGBA_UNORM_BLOCK", VK_FORMAT_BC1_RGBA_UNORM_BLOCK},
    {"VK_FORMAT_BC1_RGBA_SRGB_BLOCK", VK_FORMAT_BC1_RGBA_SRGB_BLOCK},
    {"VK_FORMAT_BC3_UNORM_BLOCK", VK_FORMAT_BC3_UNORM_BLOCK},
    {"VK_FORMAT_BC3_SRGB_BLOCK", VK_FORMAT_BC3_SRGB_BLOCK},
    {"VK_FORMAT_BC7_UNORM_BLOCK", VK_FORMAT_BC7_UNORM_BLOCK},
    {"VK_FORMAT_BC7_SRGB_BLOCK", VK_FORMAT_BC7_SRGB_BLOCK},
    {"VK_FORMAT_D16_UNORM", VK_FORMAT_D16_UNORM},
    {"VK_FORMAT_D24_UNORM_S8_UINT", VK_FORMAT_D24_UNORM_S8_UINT},
    {"VK_FORMAT_D32_SFLOAT", VK_FORMAT_D32_SFLOAT}
};
#define FORMAT_COUNT (sizeof(formats) / sizeof(formats[0]))

typedef struct {
    VkPhysicalDeviceProperties properties;
    VkPhysicalDeviceFeatures2 features;
    VkPhysicalDeviceTimelineSemaphoreFeatures timeline;
    VkPhysicalDeviceDescriptorIndexingFeatures indexing;
    VkPhysicalDeviceSamplerYcbcrConversionFeatures ycbcr;
    VkPhysicalDeviceRobustness2FeaturesEXT robustness2;
    VkPhysicalDeviceVertexAttributeDivisorFeaturesEXT divisor;
    int query_timeline, query_indexing, query_ycbcr;
    int query_robustness2, query_divisor;
    VkPhysicalDeviceMemoryProperties memory;
    uint32_t extension_count, queue_count;
    VkExtensionProperties *extensions;
    VkQueueFamilyProperties *queues;
    VkFormatProperties format_properties[FORMAT_COUNT];
} DeviceReport;

static unsigned validation_errors;
static VKAPI_ATTR VkBool32 VKAPI_CALL debug_message(
    VkDebugUtilsMessageSeverityFlagBitsEXT severity,
    VkDebugUtilsMessageTypeFlagsEXT type,
    const VkDebugUtilsMessengerCallbackDataEXT *data, void *user) {
    (void)type; (void)user;
    if (severity & VK_DEBUG_UTILS_MESSAGE_SEVERITY_ERROR_BIT_EXT) ++validation_errors;
    fprintf(stderr, "[vulkan-probe] %s\n", data->pMessage ? data->pMessage : "validation message");
    return VK_FALSE;
}

static void json_string(const char *text) {
    const unsigned char *p = (const unsigned char *)text;
    putchar('"');
    while (*p) {
        if (*p == '"' || *p == '\\') { putchar('\\'); putchar(*p); }
        else if (*p < 32) printf("\\u%04x", (unsigned)*p);
        else putchar(*p);
        ++p;
    }
    putchar('"');
}
static const char *boolean(VkBool32 value) { return value ? "true" : "false"; }
static void version(uint32_t v) {
    printf("\"%u.%u.%u\"", VK_API_VERSION_MAJOR(v), VK_API_VERSION_MINOR(v), VK_API_VERSION_PATCH(v));
}
static int api_at_least(uint32_t api, unsigned major, unsigned minor) {
    return VK_API_VERSION_MAJOR(api) > major || (VK_API_VERSION_MAJOR(api) == major && VK_API_VERSION_MINOR(api) >= minor);
}
static int extension_present(const VkExtensionProperties *extensions, uint32_t count, const char *name) {
    uint32_t i;
    for (i = 0; i < count; ++i) if (!strcmp(extensions[i].extensionName, name)) return 1;
    return 0;
}
static int extension_compare(const void *a, const void *b) {
    return strcmp(((const VkExtensionProperties *)a)->extensionName, ((const VkExtensionProperties *)b)->extensionName);
}

/* Retry VK_INCOMPLETE rather than publishing a silently truncated inventory. */
static VkResult enumerate_extensions(VkPhysicalDevice device, VkExtensionProperties **out, uint32_t *count) {
    unsigned attempt;
    *out = NULL; *count = 0;
    for (attempt = 0; attempt < 4; ++attempt) {
        VkResult rc;
        uint32_t n = 0;
        VkExtensionProperties *items;
        rc = device ? vkEnumerateDeviceExtensionProperties(device, NULL, &n, NULL) : vkEnumerateInstanceExtensionProperties(NULL, &n, NULL);
        if (rc != VK_SUCCESS) return rc;
        if (!n) return VK_SUCCESS;
        items = calloc(n, sizeof(*items));
        if (!items) return VK_ERROR_OUT_OF_HOST_MEMORY;
        rc = device ? vkEnumerateDeviceExtensionProperties(device, NULL, &n, items) : vkEnumerateInstanceExtensionProperties(NULL, &n, items);
        if (rc == VK_SUCCESS) {
            qsort(items, n, sizeof(*items), extension_compare);
            *out = items; *count = n;
            return VK_SUCCESS;
        }
        free(items);
        if (rc != VK_INCOMPLETE) return rc;
    }
    return VK_INCOMPLETE;
}

static VkResult enumerate_devices(VkInstance instance, VkPhysicalDevice **out, uint32_t *count) {
    unsigned attempt;
    *out = NULL; *count = 0;
    for (attempt = 0; attempt < 4; ++attempt) {
        uint32_t n = 0;
        VkPhysicalDevice *items;
        VkResult rc = vkEnumeratePhysicalDevices(instance, &n, NULL);
        if (rc != VK_SUCCESS) return rc;
        if (!n) return VK_SUCCESS;
        items = calloc(n, sizeof(*items));
        if (!items) return VK_ERROR_OUT_OF_HOST_MEMORY;
        rc = vkEnumeratePhysicalDevices(instance, &n, items);
        if (rc == VK_SUCCESS) { *out = items; *count = n; return VK_SUCCESS; }
        free(items);
        if (rc != VK_INCOMPLETE) return rc;
    }
    return VK_INCOMPLETE;
}

static VkResult query_device(VkPhysicalDevice device, uint32_t instance_api, DeviceReport *r) {
    uint32_t api;
    size_t i;
    void **next;
    VkResult rc;
    vkGetPhysicalDeviceProperties(device, &r->properties);
    api = r->properties.apiVersion < instance_api ? r->properties.apiVersion : instance_api;
    rc = enumerate_extensions(device, &r->extensions, &r->extension_count);
    if (rc != VK_SUCCESS) return rc;
    r->query_timeline = api_at_least(api, 1, 2) || extension_present(r->extensions, r->extension_count, VK_KHR_TIMELINE_SEMAPHORE_EXTENSION_NAME);
    r->query_indexing = api_at_least(api, 1, 2) || extension_present(r->extensions, r->extension_count, VK_EXT_DESCRIPTOR_INDEXING_EXTENSION_NAME);
    r->query_ycbcr = api_at_least(api, 1, 1) || extension_present(r->extensions, r->extension_count, VK_KHR_SAMPLER_YCBCR_CONVERSION_EXTENSION_NAME);
    r->query_robustness2 = extension_present(r->extensions, r->extension_count, VK_EXT_ROBUSTNESS_2_EXTENSION_NAME);
    r->query_divisor = extension_present(r->extensions, r->extension_count, VK_EXT_VERTEX_ATTRIBUTE_DIVISOR_EXTENSION_NAME);
    r->features.sType = VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_FEATURES_2;
    r->timeline.sType = VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_TIMELINE_SEMAPHORE_FEATURES;
    r->indexing.sType = VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_DESCRIPTOR_INDEXING_FEATURES;
    r->ycbcr.sType = VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_SAMPLER_YCBCR_CONVERSION_FEATURES;
    r->robustness2.sType = VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_ROBUSTNESS_2_FEATURES_EXT;
    r->divisor.sType = VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_VERTEX_ATTRIBUTE_DIVISOR_FEATURES_EXT;
    next = &r->features.pNext;
    if (r->query_timeline) { *next = &r->timeline; next = &r->timeline.pNext; }
    if (r->query_indexing) { *next = &r->indexing; next = &r->indexing.pNext; }
    if (r->query_ycbcr) { *next = &r->ycbcr; next = &r->ycbcr.pNext; }
    if (r->query_robustness2) { *next = &r->robustness2; next = &r->robustness2.pNext; }
    if (r->query_divisor) { *next = &r->divisor; }
    vkGetPhysicalDeviceFeatures2(device, &r->features);
    vkGetPhysicalDeviceMemoryProperties(device, &r->memory);
    vkGetPhysicalDeviceQueueFamilyProperties(device, &r->queue_count, NULL);
    if (r->queue_count) {
        r->queues = calloc(r->queue_count, sizeof(*r->queues));
        if (!r->queues) return VK_ERROR_OUT_OF_HOST_MEMORY;
        vkGetPhysicalDeviceQueueFamilyProperties(device, &r->queue_count, r->queues);
    }
    for (i = 0; i < FORMAT_COUNT; ++i) vkGetPhysicalDeviceFormatProperties(device, formats[i].format, &r->format_properties[i]);
    return VK_SUCCESS;
}

static void print_device(const DeviceReport *r, uint32_t index) {
    const VkPhysicalDeviceLimits *l = &r->properties.limits;
    uint32_t i;
    uint64_t local_bytes = 0;
    printf("    {\n      \"index\": %u, \"name\": ", index); json_string(r->properties.deviceName);
    printf(",\n      \"vendorID\": %u, \"deviceID\": %u, \"deviceType\": %u,\n      \"apiVersion\": %u, \"api_version\": ", r->properties.vendorID, r->properties.deviceID, r->properties.deviceType, r->properties.apiVersion);
    version(r->properties.apiVersion);
    printf(", \"driverVersion\": %u,\n      \"features\": {\n", r->properties.driverVersion);
#define FEATURE(name) printf("        \"" #name "\": %s,\n", boolean(r->features.features.name))
    FEATURE(robustBufferAccess); FEATURE(textureCompressionBC); FEATURE(occlusionQueryPrecise);
    FEATURE(pipelineStatisticsQuery); FEATURE(shaderInt64); FEATURE(independentBlend);
    FEATURE(multiDrawIndirect); FEATURE(drawIndirectFirstInstance);
#undef FEATURE
#define ROBUSTNESS2(name) printf("        \"" #name "\": %s,\n", r->query_robustness2 ? boolean(r->robustness2.name) : "null")
    ROBUSTNESS2(robustBufferAccess2); ROBUSTNESS2(robustImageAccess2); ROBUSTNESS2(nullDescriptor);
#undef ROBUSTNESS2
    printf("        \"vertexAttributeInstanceRateDivisor\": %s,\n", r->query_divisor ? boolean(r->divisor.vertexAttributeInstanceRateDivisor) : "null");
    printf("        \"timelineSemaphore\": %s,\n", r->query_timeline ? boolean(r->timeline.timelineSemaphore) : "null");
    printf("        \"samplerYcbcrConversion\": %s,\n", r->query_ycbcr ? boolean(r->ycbcr.samplerYcbcrConversion) : "null");
#define INDEXING(name) printf("        \"" #name "\": %s,\n", r->query_indexing ? boolean(r->indexing.name) : "null")
    INDEXING(runtimeDescriptorArray); INDEXING(descriptorBindingPartiallyBound);
    INDEXING(descriptorBindingVariableDescriptorCount); INDEXING(descriptorBindingSampledImageUpdateAfterBind);
    INDEXING(shaderSampledImageArrayNonUniformIndexing);
#undef INDEXING
    printf("        \"shaderStorageBufferArrayNonUniformIndexing\": %s\n      },\n", r->query_indexing ? boolean(r->indexing.shaderStorageBufferArrayNonUniformIndexing) : "null");
    printf("      \"limits\": {\"maxColorAttachments\": %u, \"maxImageDimension2D\": %u, \"maxStorageBufferRange\": %u, \"maxPerStageDescriptorSampledImages\": %u, \"maxBoundDescriptorSets\": %u, \"timestampComputeAndGraphics\": %s},\n", l->maxColorAttachments, l->maxImageDimension2D, l->maxStorageBufferRange, l->maxPerStageDescriptorSampledImages, l->maxBoundDescriptorSets, boolean(l->timestampComputeAndGraphics));
    printf("      \"memory_heaps\": [");
    for (i = 0; i < r->memory.memoryHeapCount; ++i) {
        const VkMemoryHeap *h = &r->memory.memoryHeaps[i];
        if (h->flags & VK_MEMORY_HEAP_DEVICE_LOCAL_BIT) local_bytes += h->size;
        printf("%s{\"bytes\": %" PRIu64 ", \"flags\": %u, \"device_local\": %s}", i ? ", " : "", (uint64_t)h->size, h->flags, boolean(h->flags & VK_MEMORY_HEAP_DEVICE_LOCAL_BIT));
    }
    printf("],\n      \"device_local_heap_bytes\": %" PRIu64 ",\n      \"queue_families\": [", local_bytes);
    for (i = 0; i < r->queue_count; ++i) {
        const VkQueueFamilyProperties *q = &r->queues[i];
        printf("%s{\"index\": %u, \"count\": %u, \"flags\": %u, \"graphics\": %s, \"compute\": %s, \"transfer\": %s, \"timestampValidBits\": %u}", i ? ", " : "", i, q->queueCount, q->queueFlags, boolean(q->queueFlags & VK_QUEUE_GRAPHICS_BIT), boolean(q->queueFlags & VK_QUEUE_COMPUTE_BIT), boolean(q->queueFlags & VK_QUEUE_TRANSFER_BIT), q->timestampValidBits);
    }
    printf("],\n      \"formats\": {\n");
    for (i = 0; i < FORMAT_COUNT; ++i) {
        const VkFormatProperties *p = &r->format_properties[i];
        printf("        "); json_string(formats[i].name);
        printf(": {\"value\": %u, \"linearTilingFeatures\": %u, \"optimalTilingFeatures\": %u, \"bufferFeatures\": %u, \"sampled_optimal\": %s, \"color_attachment_optimal\": %s, \"depth_stencil_optimal\": %s}%s\n", (unsigned)formats[i].format, p->linearTilingFeatures, p->optimalTilingFeatures, p->bufferFeatures, boolean(p->optimalTilingFeatures & VK_FORMAT_FEATURE_SAMPLED_IMAGE_BIT), boolean(p->optimalTilingFeatures & VK_FORMAT_FEATURE_COLOR_ATTACHMENT_BIT), boolean(p->optimalTilingFeatures & VK_FORMAT_FEATURE_DEPTH_STENCIL_ATTACHMENT_BIT), i + 1 < FORMAT_COUNT ? "," : "");
    }
    printf("      },\n      \"extensions\": [");
    for (i = 0; i < r->extension_count; ++i) { if (i) printf(", "); json_string(r->extensions[i].extensionName); }
    printf("]\n    }");
}

int main(int argc, char **argv) {
    VkInstance instance = VK_NULL_HANDLE;
    VkPhysicalDevice *devices = NULL;
    DeviceReport *reports = NULL;
    VkExtensionProperties *instance_extensions = NULL;
    uint32_t instance_extension_count = 0, device_count = 0, i;
    uint32_t loader_api = VK_API_VERSION_1_0, requested_api;
    VkResult rc = VK_SUCCESS;
    const char *stage = "loader", *enabled_extensions[2];
    uint32_t enabled_extension_count = 0;
    int validation = argc == 2 && !strcmp(argv[1], "--validation");
    const char *layer = "VK_LAYER_KHRONOS_validation";
    VkDebugUtilsMessengerEXT messenger = VK_NULL_HANDLE;
    PFN_vkDestroyDebugUtilsMessengerEXT destroy_messenger = NULL;
    PFN_vkEnumerateInstanceVersion enumerate_version;
    VkApplicationInfo app = {0};
    VkInstanceCreateInfo info = {0};
    VkDebugUtilsMessengerCreateInfoEXT debug_info = {0};
    if (argc > 2 || (argc == 2 && !validation)) {
        fprintf(stderr, "usage: me1_vulkan_probe [--validation]\n"); return 2;
    }
    enumerate_version = (PFN_vkEnumerateInstanceVersion)vkGetInstanceProcAddr(VK_NULL_HANDLE, "vkEnumerateInstanceVersion");
    if (enumerate_version) { rc = enumerate_version(&loader_api); if (rc != VK_SUCCESS) goto cleanup; }
    if (!api_at_least(loader_api, 1, 1)) { rc = VK_ERROR_INCOMPATIBLE_DRIVER; goto cleanup; }
    requested_api = loader_api < VK_API_VERSION_1_3 ? loader_api : VK_API_VERSION_1_3;
    stage = "instance_extensions";
    rc = enumerate_extensions(VK_NULL_HANDLE, &instance_extensions, &instance_extension_count);
    if (rc != VK_SUCCESS) goto cleanup;
    info.sType = VK_STRUCTURE_TYPE_INSTANCE_CREATE_INFO;
    if (extension_present(instance_extensions, instance_extension_count, VK_KHR_PORTABILITY_ENUMERATION_EXTENSION_NAME)) {
        enabled_extensions[enabled_extension_count++] = VK_KHR_PORTABILITY_ENUMERATION_EXTENSION_NAME;
        info.flags |= VK_INSTANCE_CREATE_ENUMERATE_PORTABILITY_BIT_KHR;
    }
    if (validation) {
        if (!extension_present(instance_extensions, instance_extension_count, VK_EXT_DEBUG_UTILS_EXTENSION_NAME)) { rc = VK_ERROR_EXTENSION_NOT_PRESENT; goto cleanup; }
        enabled_extensions[enabled_extension_count++] = VK_EXT_DEBUG_UTILS_EXTENSION_NAME;
        info.enabledLayerCount = 1; info.ppEnabledLayerNames = &layer;
        debug_info.sType = VK_STRUCTURE_TYPE_DEBUG_UTILS_MESSENGER_CREATE_INFO_EXT;
        debug_info.messageSeverity = VK_DEBUG_UTILS_MESSAGE_SEVERITY_WARNING_BIT_EXT | VK_DEBUG_UTILS_MESSAGE_SEVERITY_ERROR_BIT_EXT;
        debug_info.messageType = VK_DEBUG_UTILS_MESSAGE_TYPE_GENERAL_BIT_EXT | VK_DEBUG_UTILS_MESSAGE_TYPE_VALIDATION_BIT_EXT | VK_DEBUG_UTILS_MESSAGE_TYPE_PERFORMANCE_BIT_EXT;
        debug_info.pfnUserCallback = debug_message;
        info.pNext = &debug_info;
    }
    app.sType = VK_STRUCTURE_TYPE_APPLICATION_INFO;
    app.pApplicationName = "me1-sw2 capability probe"; app.applicationVersion = 1;
    app.pEngineName = "headless-query-only"; app.apiVersion = requested_api;
    info.pApplicationInfo = &app;
    info.enabledExtensionCount = enabled_extension_count; info.ppEnabledExtensionNames = enabled_extensions;
    stage = "vkCreateInstance";
    rc = vkCreateInstance(&info, NULL, &instance);
    if (rc != VK_SUCCESS) goto cleanup;
    if (validation) {
        PFN_vkCreateDebugUtilsMessengerEXT create = (PFN_vkCreateDebugUtilsMessengerEXT)vkGetInstanceProcAddr(instance, "vkCreateDebugUtilsMessengerEXT");
        destroy_messenger = (PFN_vkDestroyDebugUtilsMessengerEXT)vkGetInstanceProcAddr(instance, "vkDestroyDebugUtilsMessengerEXT");
        stage = "debug_messenger";
        if (!create || !destroy_messenger) { rc = VK_ERROR_EXTENSION_NOT_PRESENT; goto cleanup; }
        rc = create(instance, &debug_info, NULL, &messenger);
        if (rc != VK_SUCCESS) goto cleanup;
    }
    stage = "physical_devices";
    rc = enumerate_devices(instance, &devices, &device_count);
    if (rc != VK_SUCCESS) goto cleanup;
    if (device_count) {
        reports = calloc(device_count, sizeof(*reports));
        if (!reports) { rc = VK_ERROR_OUT_OF_HOST_MEMORY; goto cleanup; }
    }
    stage = "device_queries";
    for (i = 0; i < device_count; ++i) { rc = query_device(devices[i], requested_api, &reports[i]); if (rc != VK_SUCCESS) goto cleanup; }

cleanup:
    if (messenger && destroy_messenger) destroy_messenger(instance, messenger, NULL);
    if (instance) vkDestroyInstance(instance, NULL);
    free(devices); free(instance_extensions);
    if (rc == VK_SUCCESS) {
        printf("{\n  \"format\": \"me1-sw2.vulkan-capabilities\", \"version\": 1,\n  \"platform\": ");
#if defined(_WIN32)
        json_string("windows");
#elif defined(__linux__)
        json_string("linux");
#else
        json_string("other");
#endif
        printf(",\n  \"scope\": \"physical-device-query-only\", \"console_validated\": false,\n  \"loader_api\": "); version(loader_api);
        printf(", \"requested_api\": "); version(requested_api);
        printf(",\n  \"validation_requested\": %s, \"validation_error_count\": %u,\n  \"devices\": [\n", validation ? "true" : "false", validation_errors);
        for (i = 0; i < device_count; ++i) { if (i) printf(",\n"); print_device(&reports[i], i); }
        printf("\n  ]\n}\n");
    } else {
        printf("{\"format\":\"me1-sw2.vulkan-capabilities\",\"version\":1,\"error\":"); json_string(stage);
        printf(",\"vk_result\":%d}\n", (int)rc);
    }
    if (reports) {
        for (i = 0; i < device_count; ++i) { free(reports[i].extensions); free(reports[i].queues); }
        free(reports);
    }
    return rc != VK_SUCCESS || validation_errors ? 1 : 0;
}
