/* T3983 R2 Page-Fault & svcSetMemoryPermission Microprobe (Switch 2, libounce + ouncevk).
 * Headless autonomous NRO: measures in <10s, writes sdmc:/me1/r2-probe.txt, exits cleanly.
 */
#include <errno.h>
#include <inttypes.h>
#include <stdarg.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/stat.h>
#include <unistd.h>

#include <switch.h>
#define VK_USE_PLATFORM_VI_NN 1
#include <vulkan/vulkan.h>

#define PAGE_SIZE_4K    0x1000u
#define NUM_FAULT_PAGES 100u
#define TOGGLE_PAIRS    500u   /* 500 RO + 500 RW = 1000 svcSetMemoryPermission calls */
#define ARENA_SIZE      (64ull << 20)
#define ARENA_ALIGN     0x200000ull
#define ARENA_TEST_OFF  0x200000ull

typedef struct {
    volatile uint32_t watch_active;       /* +0x00 */
    volatile uint32_t fault_limit;        /* +0x04 */
    volatile uint64_t watch_start;        /* +0x08 */
    volatile uint64_t watch_end;          /* +0x10 */
    volatile uint64_t fault_count;        /* +0x18 */
    volatile uint64_t unhandled_count;    /* +0x20 */
    volatile uint64_t svc_fail_count;     /* +0x28 */
    volatile uint64_t last_page;          /* +0x30 */
    volatile uint64_t last_far;           /* +0x38 */
    volatile uint64_t last_elr;           /* +0x40 */
    volatile uint32_t last_esr;           /* +0x48 */
    volatile int32_t  last_svc_rc;        /* +0x4c */
    volatile uint64_t last_error_desc;    /* +0x50 */
} R2PfState;

R2PfState g_r2_pf_state;

static volatile uint32_t g_probe_done = 0;
static FILE *g_log = NULL;

static void probe_log(const char *fmt, ...) {
    if (!g_log) return;
    va_list ap;
    va_start(ap, fmt);
    vfprintf(g_log, fmt, ap);
    va_end(ap);
    fflush(g_log);
    fsync(fileno(g_log));
}

static uint64_t now_ns(void) {
    return armTicksToNs(armGetSystemTick());
}

static void watchdog_thread(void *unused) {
    (void)unused;
    for (int i = 0; i < 150; i++) {
        if (__atomic_load_n(&g_probe_done, __ATOMIC_ACQUIRE)) return;
        svcSleepThread(100000000ULL);
    }
    if (!__atomic_load_n(&g_probe_done, __ATOMIC_ACQUIRE)) {
        svcOutputDebugString("T3983_WATCHDOG_TIMEOUT\n", 23);
        svcExitProcess();
    }
}

static const char *memtype_name(u32 t) {
    switch (t & MemState_Type) {
    case MemType_Unmapped: return "Unmapped";
    case MemType_Io: return "Io";
    case MemType_Normal: return "Normal";
    case MemType_CodeStatic: return "CodeStatic";
    case MemType_CodeMutable: return "CodeMutable";
    case MemType_Heap: return "Heap";
    case MemType_SharedMem: return "SharedMem";
    case MemType_WeirdMappedMem: return "WeirdMappedMem";
    case MemType_ModuleCodeStatic: return "ModuleCodeStatic";
    case MemType_ModuleCodeMutable: return "ModuleCodeMutable";
    case MemType_IpcBuffer0: return "IpcBuffer0";
    case MemType_MappedMemory: return "MappedMemory";
    case MemType_ThreadLocal: return "ThreadLocal";
    case MemType_TransferMemIsolated: return "TransferMemIsolated";
    case MemType_TransferMem: return "TransferMem";
    case MemType_ProcessMem: return "ProcessMem";
    case MemType_Reserved: return "Reserved";
    case MemType_KernelStack: return "KernelStack";
    case MemType_CodeReadOnly: return "CodeReadOnly";
    case MemType_CodeWritable: return "CodeWritable";
    case MemType_Insecure: return "Insecure";
    default: return "Other";
    }
}

static void log_query_mem(const char *tag, const void *addr) {
    MemoryInfo mi;
    u32 pageinfo = 0;
    memset(&mi, 0, sizeof(mi));
    Result rc = svcQueryMemory(&mi, &pageinfo, (u64)(uintptr_t)addr);
    probe_log("%s rc=0x%x base=0x%llx size=0x%llx type=0x%x(%s) attr=0x%x perm=0x%x pageinfo=0x%x ipc_ref=%u dev_ref=%u\n",
         tag, (unsigned)rc,
         (unsigned long long)mi.addr, (unsigned long long)mi.size,
         (unsigned)mi.type, memtype_name(mi.type),
         (unsigned)mi.attr, (unsigned)mi.perm, (unsigned)pageinfo,
         (unsigned)mi.ipc_refcount, (unsigned)mi.device_refcount);
}

static int probe_perm_case(const char *name, uint8_t *base) {
    probe_log("\n[%s_perm]\n", name);
    probe_log("probe_ptr=0x%llx pages=%u\n", (unsigned long long)(uintptr_t)base, NUM_FAULT_PAGES);

    log_query_mem("query_init", base);

    Result rc_ro = svcSetMemoryPermission(base, PAGE_SIZE_4K, Perm_R);
    MemoryInfo mi_ro;
    u32 pi_ro = 0;
    memset(&mi_ro, 0, sizeof(mi_ro));
    Result qrc_ro = svcQueryMemory(&mi_ro, &pi_ro, (u64)(uintptr_t)base);
    probe_log("set_ro rc=0x%x ok=%d query_rc=0x%x type=0x%x attr=0x%x perm=0x%x\n",
              (unsigned)rc_ro, R_SUCCEEDED(rc_ro) ? 1 : 0, (unsigned)qrc_ro,
              (unsigned)mi_ro.type, (unsigned)mi_ro.attr, (unsigned)mi_ro.perm);

    Result rc_rw = svcSetMemoryPermission(base, PAGE_SIZE_4K, Perm_Rw);
    MemoryInfo mi_rw;
    u32 pi_rw = 0;
    memset(&mi_rw, 0, sizeof(mi_rw));
    Result qrc_rw = svcQueryMemory(&mi_rw, &pi_rw, (u64)(uintptr_t)base);
    probe_log("set_rw rc=0x%x ok=%d query_rc=0x%x type=0x%x attr=0x%x perm=0x%x\n",
              (unsigned)rc_rw, R_SUCCEEDED(rc_rw) ? 1 : 0, (unsigned)qrc_rw,
              (unsigned)mi_rw.type, (unsigned)mi_rw.attr, (unsigned)mi_rw.perm);

    if (R_FAILED(rc_ro) || R_FAILED(rc_rw)) {
        probe_log("perm_toggle=SKIPPED reason=set_memory_permission_failed\n");
        return 0;
    }

    uint64_t t0 = now_ns();
    Result toggle_err = 0;
    uint32_t toggle_calls = 0;
    for (uint32_t i = 0; i < TOGGLE_PAIRS; i++) {
        Result r1 = svcSetMemoryPermission(base, PAGE_SIZE_4K, Perm_R);
        toggle_calls++;
        if (R_FAILED(r1)) { toggle_err = r1; break; }
        Result r2 = svcSetMemoryPermission(base, PAGE_SIZE_4K, Perm_Rw);
        toggle_calls++;
        if (R_FAILED(r2)) { toggle_err = r2; break; }
    }
    uint64_t t1 = now_ns();
    uint64_t dt_ns = t1 - t0;
    double total_us = (double)dt_ns / 1000.0;
    double us_per_call = toggle_calls ? (total_us / (double)toggle_calls) : 0.0;
    probe_log("perm_toggle calls=%u err=0x%x total_ns=%llu total_us=%.3f us_per_call=%.3f\n",
              toggle_calls, (unsigned)toggle_err,
              (unsigned long long)dt_ns, total_us, us_per_call);

    svcSetMemoryPermission(base, (u64)NUM_FAULT_PAGES * PAGE_SIZE_4K, Perm_Rw);

    if (R_SUCCEEDED(qrc_ro) && mi_ro.perm != Perm_R) {
        probe_log("ro_capable=0 reason=query_after_ro_perm_0x%x\n", (unsigned)mi_ro.perm);
        return 0;
    }
    probe_log("ro_capable=1\n");
    return 1;
}

static void probe_fault_case(const char *name, uint8_t *base, uint32_t case_id) {
    probe_log("\n[%s_fault]\n", name);
    uint32_t magic = 0x52320000u ^ (case_id << 12);
    for (uint32_t i = 0; i < NUM_FAULT_PAGES; i++) {
        volatile uint32_t *p = (volatile uint32_t *)(base + (size_t)i * PAGE_SIZE_4K);
        *p = 0xDEADBEEFu;
    }

    memset(&g_r2_pf_state, 0, sizeof(g_r2_pf_state));
    g_r2_pf_state.fault_limit = NUM_FAULT_PAGES + 4u;
    g_r2_pf_state.watch_start = (uint64_t)(uintptr_t)base;
    g_r2_pf_state.watch_end = (uint64_t)(uintptr_t)base + (uint64_t)NUM_FAULT_PAGES * PAGE_SIZE_4K;

    Result batch_ro = svcSetMemoryPermission(base, (u64)NUM_FAULT_PAGES * PAGE_SIZE_4K, Perm_R);
    if (R_FAILED(batch_ro)) {
        probe_log("fault_test=SKIPPED reason=batch_set_ro_failed_0x%x\n", (unsigned)batch_ro);
        svcSetMemoryPermission(base, (u64)NUM_FAULT_PAGES * PAGE_SIZE_4K, Perm_Rw);
        return;
    }

    probe_log("fault_test=STARTING pages=%u\n", NUM_FAULT_PAGES);
    __atomic_store_n(&g_r2_pf_state.watch_active, 1u, __ATOMIC_RELEASE);
    __asm__ volatile("dsb ish\n\tisb" ::: "memory");

    uint64_t ft0 = now_ns();
    for (uint32_t i = 0; i < NUM_FAULT_PAGES; i++) {
        volatile uint32_t *p = (volatile uint32_t *)(base + (size_t)i * PAGE_SIZE_4K);
        *p = magic + i;
    }
    uint64_t ft1 = now_ns();

    __atomic_store_n(&g_r2_pf_state.watch_active, 0u, __ATOMIC_RELEASE);
    __asm__ volatile("dmb ish" ::: "memory");

    uint32_t verified = 0;
    for (uint32_t i = 0; i < NUM_FAULT_PAGES; i++) {
        volatile uint32_t *p = (volatile uint32_t *)(base + (size_t)i * PAGE_SIZE_4K);
        if (*p == magic + i) verified++;
    }

    svcSetMemoryPermission(base, (u64)NUM_FAULT_PAGES * PAGE_SIZE_4K, Perm_Rw);

    uint64_t fdt_ns = ft1 - ft0;
    double ftotal_us = (double)fdt_ns / 1000.0;
    double us_per_fault = g_r2_pf_state.fault_count
                              ? (ftotal_us / (double)g_r2_pf_state.fault_count)
                              : 0.0;

    probe_log("fault_test=DONE faults=%llu/%u verified=%u/%u total_ns=%llu total_us=%.3f us_per_fault=%.3f "
              "svc_fails=%llu last_svc_rc=0x%x unhandled=%llu last_desc=0x%llx last_esr=0x%x last_far=0x%llx last_elr=0x%llx\n",
              (unsigned long long)g_r2_pf_state.fault_count, NUM_FAULT_PAGES,
              verified, NUM_FAULT_PAGES,
              (unsigned long long)fdt_ns, ftotal_us, us_per_fault,
              (unsigned long long)g_r2_pf_state.svc_fail_count,
              (unsigned)g_r2_pf_state.last_svc_rc,
              (unsigned long long)g_r2_pf_state.unhandled_count,
              (unsigned long long)g_r2_pf_state.last_error_desc,
              (unsigned)g_r2_pf_state.last_esr,
              (unsigned long long)g_r2_pf_state.last_far,
              (unsigned long long)g_r2_pf_state.last_elr);

    if (g_r2_pf_state.fault_count == 0 && verified == NUM_FAULT_PAGES) {
        probe_log("fault_note=writes_succeeded_without_fault_ro_not_enforced_by_environment\n");
    }
}

typedef struct {
    VkInstance       instance;
    VkSurfaceKHR     surface;
    VkPhysicalDevice pd;
    VkDevice         device;
    VkBuffer         buffer;
    VkDeviceMemory   memory;
    void            *mapped;
    int              imported_ok;
} T351VkCtx;

static int ext_in_list(const VkExtensionProperties *exts, uint32_t count, const char *name) {
    for (uint32_t i = 0; i < count; i++) {
        if (strcmp(exts[i].extensionName, name) == 0) return 1;
    }
    return 0;
}

static int setup_t351_vulkan(T351VkCtx *ctx, void *arena, uint64_t arena_size) {
    memset(ctx, 0, sizeof(*ctx));
    probe_log("\n[t351_vulkan_setup]\n");

    uint32_t iext_count = 0;
    VkResult vr = vkEnumerateInstanceExtensionProperties(NULL, &iext_count, NULL);
    probe_log("vkEnumerateInstanceExtensionProperties rc=%d count=%u\n", (int)vr, iext_count);
    if (vr != VK_SUCCESS) {
        probe_log("t351_import_ok=0 fail_stage=enum_instance_ext vk_rc=%d\n", (int)vr);
        return 0;
    }

    VkExtensionProperties *iexts = calloc(iext_count ? iext_count : 1u, sizeof(*iexts));
    if (!iexts) {
        probe_log("t351_import_ok=0 fail_stage=oom_iext\n");
        return 0;
    }
    vkEnumerateInstanceExtensionProperties(NULL, &iext_count, iexts);
    int has_surf = ext_in_list(iexts, iext_count, VK_KHR_SURFACE_EXTENSION_NAME);
    int has_vi   = ext_in_list(iexts, iext_count, VK_NN_VI_SURFACE_EXTENSION_NAME);
    free(iexts);

    const char *inst_exts[2] = { VK_KHR_SURFACE_EXTENSION_NAME, VK_NN_VI_SURFACE_EXTENSION_NAME };
    VkApplicationInfo app = {
        .sType = VK_STRUCTURE_TYPE_APPLICATION_INFO,
        .pApplicationName = "t3983-r2-probe",
        .apiVersion = VK_API_VERSION_1_3,
    };
    VkInstanceCreateInfo ici = {
        .sType = VK_STRUCTURE_TYPE_INSTANCE_CREATE_INFO,
        .pApplicationInfo = &app,
        .enabledExtensionCount = (has_surf && has_vi) ? 2u : 0u,
        .ppEnabledExtensionNames = inst_exts,
    };
    vr = vkCreateInstance(&ici, NULL, &ctx->instance);
    probe_log("vkCreateInstance rc=%d surf_exts=%d\n", (int)vr, (has_surf && has_vi) ? 1 : 0);
    if (vr != VK_SUCCESS) {
        probe_log("t351_import_ok=0 fail_stage=vkCreateInstance vk_rc=%d\n", (int)vr);
        return 0;
    }

    if (has_surf && has_vi) {
        VkViSurfaceCreateInfoNN sci = {
            .sType = VK_STRUCTURE_TYPE_VI_SURFACE_CREATE_INFO_NN,
            .window = nwindowGetDefault(),
        };
        vr = vkCreateViSurfaceNN(ctx->instance, &sci, NULL, &ctx->surface);
        probe_log("vkCreateViSurfaceNN rc=%d\n", (int)vr);
        if (vr != VK_SUCCESS) {
            ctx->surface = VK_NULL_HANDLE;
        }
    }

    uint32_t npd = 0;
    vr = vkEnumeratePhysicalDevices(ctx->instance, &npd, NULL);
    probe_log("vkEnumeratePhysicalDevices rc=%d count=%u\n", (int)vr, npd);
    if (vr != VK_SUCCESS || npd == 0) {
        probe_log("t351_import_ok=0 fail_stage=vkEnumeratePhysicalDevices vk_rc=%d count=%u\n", (int)vr, npd);
        return 0;
    }
    npd = 1;
    vkEnumeratePhysicalDevices(ctx->instance, &npd, &ctx->pd);

    VkPhysicalDeviceExternalMemoryHostPropertiesEXT hp = {
        .sType = VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_EXTERNAL_MEMORY_HOST_PROPERTIES_EXT,
    };
    VkPhysicalDeviceMaintenance3Properties m3 = {
        .sType = VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_MAINTENANCE_3_PROPERTIES,
        .pNext = &hp,
    };
    VkPhysicalDeviceMaintenance4Properties m4 = {
        .sType = VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_MAINTENANCE_4_PROPERTIES,
        .pNext = &m3,
    };
    VkPhysicalDeviceProperties2 p2 = {
        .sType = VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_PROPERTIES_2,
        .pNext = &m4,
    };
    vkGetPhysicalDeviceProperties2(ctx->pd, &p2);

    VkPhysicalDeviceVulkan12Features f12 = {
        .sType = VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_VULKAN_1_2_FEATURES,
    };
    VkPhysicalDeviceFeatures2 f2 = {
        .sType = VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_FEATURES_2,
        .pNext = &f12,
    };
    vkGetPhysicalDeviceFeatures2(ctx->pd, &f2);

    probe_log("device=%s api=0x%x host_align=%llu maxBuffer=%llu maxAlloc=%llu atom=%llu bda=%u\n",
         p2.properties.deviceName, p2.properties.apiVersion,
         (unsigned long long)hp.minImportedHostPointerAlignment,
         (unsigned long long)m4.maxBufferSize,
         (unsigned long long)m3.maxMemoryAllocationSize,
         (unsigned long long)p2.properties.limits.nonCoherentAtomSize,
         (unsigned)f12.bufferDeviceAddress);

    uint32_t dext_count = 0;
    vkEnumerateDeviceExtensionProperties(ctx->pd, NULL, &dext_count, NULL);
    VkExtensionProperties *dexts = calloc(dext_count ? dext_count : 1u, sizeof(*dexts));
    vkEnumerateDeviceExtensionProperties(ctx->pd, NULL, &dext_count, dexts);
    int has_host_ext = ext_in_list(dexts, dext_count, VK_EXT_EXTERNAL_MEMORY_HOST_EXTENSION_NAME);
    free(dexts);
    probe_log("device_ext_count=%u has_external_memory_host=%d\n", dext_count, has_host_ext);
    if (!has_host_ext) {
        probe_log("t351_import_ok=0 fail_stage=missing_VK_EXT_external_memory_host\n");
        return 0;
    }

    uint32_t qcount = 0;
    vkGetPhysicalDeviceQueueFamilyProperties(ctx->pd, &qcount, NULL);
    if (qcount == 0) {
        probe_log("t351_import_ok=0 fail_stage=no_queues\n");
        return 0;
    }

    float qprio = 1.0f;
    VkDeviceQueueCreateInfo qci = {
        .sType = VK_STRUCTURE_TYPE_DEVICE_QUEUE_CREATE_INFO,
        .queueFamilyIndex = 0,
        .queueCount = 1,
        .pQueuePriorities = &qprio,
    };
    VkPhysicalDeviceVulkan12Features en12 = {
        .sType = VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_VULKAN_1_2_FEATURES,
        .bufferDeviceAddress = f12.bufferDeviceAddress,
    };
    const char *dext_names[1] = { VK_EXT_EXTERNAL_MEMORY_HOST_EXTENSION_NAME };
    VkDeviceCreateInfo dci = {
        .sType = VK_STRUCTURE_TYPE_DEVICE_CREATE_INFO,
        .pNext = &en12,
        .queueCreateInfoCount = 1,
        .pQueueCreateInfos = &qci,
        .enabledExtensionCount = 1,
        .ppEnabledExtensionNames = dext_names,
    };
    vr = vkCreateDevice(ctx->pd, &dci, NULL, &ctx->device);
    probe_log("vkCreateDevice rc=%d\n", (int)vr);
    if (vr != VK_SUCCESS) {
        probe_log("t351_import_ok=0 fail_stage=vkCreateDevice vk_rc=%d\n", (int)vr);
        return 0;
    }

    PFN_vkGetMemoryHostPointerPropertiesEXT get_host_props =
        (PFN_vkGetMemoryHostPointerPropertiesEXT)vkGetDeviceProcAddr(
            ctx->device, "vkGetMemoryHostPointerPropertiesEXT");
    if (!get_host_props) {
        probe_log("t351_import_ok=0 fail_stage=vkGetDeviceProcAddr_host_ptr\n");
        return 0;
    }

    VkBufferUsageFlags usage =
        VK_BUFFER_USAGE_TRANSFER_SRC_BIT |
        VK_BUFFER_USAGE_TRANSFER_DST_BIT |
        VK_BUFFER_USAGE_UNIFORM_BUFFER_BIT |
        VK_BUFFER_USAGE_STORAGE_BUFFER_BIT |
        VK_BUFFER_USAGE_INDEX_BUFFER_BIT |
        VK_BUFFER_USAGE_VERTEX_BUFFER_BIT |
        VK_BUFFER_USAGE_INDIRECT_BUFFER_BIT |
        (f12.bufferDeviceAddress ? VK_BUFFER_USAGE_SHADER_DEVICE_ADDRESS_BIT : 0u);

    VkExternalMemoryBufferCreateInfo ext_buf = {
        .sType = VK_STRUCTURE_TYPE_EXTERNAL_MEMORY_BUFFER_CREATE_INFO,
        .handleTypes = VK_EXTERNAL_MEMORY_HANDLE_TYPE_HOST_ALLOCATION_BIT_EXT,
    };
    VkBufferCreateInfo bci = {
        .sType = VK_STRUCTURE_TYPE_BUFFER_CREATE_INFO,
        .pNext = &ext_buf,
        .size = arena_size,
        .usage = usage,
        .sharingMode = VK_SHARING_MODE_EXCLUSIVE,
    };
    vr = vkCreateBuffer(ctx->device, &bci, NULL, &ctx->buffer);
    if (vr != VK_SUCCESS) {
        probe_log("t351_import_ok=0 fail_stage=vkCreateBuffer vk_rc=%d\n", (int)vr);
        return 0;
    }

    VkMemoryDedicatedRequirements ded_req = {
        .sType = VK_STRUCTURE_TYPE_MEMORY_DEDICATED_REQUIREMENTS,
    };
    VkMemoryRequirements2 req2 = {
        .sType = VK_STRUCTURE_TYPE_MEMORY_REQUIREMENTS_2,
        .pNext = &ded_req,
    };
    VkBufferMemoryRequirementsInfo2 req_info = {
        .sType = VK_STRUCTURE_TYPE_BUFFER_MEMORY_REQUIREMENTS_INFO_2,
        .buffer = ctx->buffer,
    };
    vkGetBufferMemoryRequirements2(ctx->device, &req_info, &req2);
    VkMemoryRequirements req = req2.memoryRequirements;

    if (ded_req.requiresDedicatedAllocation || req.size > arena_size) {
        probe_log("t351_import_ok=0 fail_stage=buffer_req ded=%u req_size=%llu arena_size=%llu\n",
             (unsigned)ded_req.requiresDedicatedAllocation,
             (unsigned long long)req.size, (unsigned long long)arena_size);
        return 0;
    }

    VkMemoryHostPointerPropertiesEXT ptr_props = {
        .sType = VK_STRUCTURE_TYPE_MEMORY_HOST_POINTER_PROPERTIES_EXT,
    };
    vr = get_host_props(ctx->device, VK_EXTERNAL_MEMORY_HANDLE_TYPE_HOST_ALLOCATION_BIT_EXT,
                        arena, &ptr_props);
    if (vr != VK_SUCCESS) {
        probe_log("t351_import_ok=0 fail_stage=vkGetMemoryHostPointerPropertiesEXT vk_rc=%d\n", (int)vr);
        return 0;
    }

    VkPhysicalDeviceMemoryProperties mp;
    vkGetPhysicalDeviceMemoryProperties(ctx->pd, &mp);
    uint32_t bits = req.memoryTypeBits & ptr_props.memoryTypeBits;
    uint32_t chosen_type = UINT32_MAX;
    int host_coherent = 0;
    for (uint32_t i = 0; i < mp.memoryTypeCount; i++) {
        if ((bits & (1u << i)) &&
            (mp.memoryTypes[i].propertyFlags & VK_MEMORY_PROPERTY_HOST_VISIBLE_BIT)) {
            chosen_type = i;
            host_coherent = (mp.memoryTypes[i].propertyFlags & VK_MEMORY_PROPERTY_HOST_COHERENT_BIT) != 0;
            if (host_coherent) break;
        }
    }
    if (chosen_type == UINT32_MAX) {
        probe_log("t351_import_ok=0 fail_stage=memory_type req_bits=0x%x ptr_bits=0x%x\n",
             req.memoryTypeBits, ptr_props.memoryTypeBits);
        return 0;
    }

    VkMemoryAllocateFlagsInfo alloc_flags = {
        .sType = VK_STRUCTURE_TYPE_MEMORY_ALLOCATE_FLAGS_INFO,
        .flags = VK_MEMORY_ALLOCATE_DEVICE_ADDRESS_BIT,
    };
    VkImportMemoryHostPointerInfoEXT import_info = {
        .sType = VK_STRUCTURE_TYPE_IMPORT_MEMORY_HOST_POINTER_INFO_EXT,
        .pNext = f12.bufferDeviceAddress ? &alloc_flags : NULL,
        .handleType = VK_EXTERNAL_MEMORY_HANDLE_TYPE_HOST_ALLOCATION_BIT_EXT,
        .pHostPointer = arena,
    };
    VkMemoryAllocateInfo mai = {
        .sType = VK_STRUCTURE_TYPE_MEMORY_ALLOCATE_INFO,
        .pNext = &import_info,
        .allocationSize = req.size,
        .memoryTypeIndex = chosen_type,
    };
    vr = vkAllocateMemory(ctx->device, &mai, NULL, &ctx->memory);
    if (vr != VK_SUCCESS) {
        probe_log("t351_import_ok=0 fail_stage=vkAllocateMemory vk_rc=%d\n", (int)vr);
        return 0;
    }

    vr = vkBindBufferMemory(ctx->device, ctx->buffer, ctx->memory, 0);
    if (vr != VK_SUCCESS) {
        probe_log("t351_import_ok=0 fail_stage=vkBindBufferMemory vk_rc=%d\n", (int)vr);
        return 0;
    }

    vr = vkMapMemory(ctx->device, ctx->memory, 0, req.size, 0, &ctx->mapped);
    if (vr != VK_SUCCESS) {
        probe_log("t351_import_ok=0 fail_stage=vkMapMemory vk_rc=%d\n", (int)vr);
        return 0;
    }

    ctx->imported_ok = 1;
    probe_log("t351_import_ok=1 req_size=%llu type_index=%u mem_flags=0x%x host_coherent=%d "
         "arena=0x%llx mapped=0x%llx mapped_eq_host=%d\n",
         (unsigned long long)req.size, chosen_type,
         (unsigned)mp.memoryTypes[chosen_type].propertyFlags, host_coherent,
         (unsigned long long)(uintptr_t)arena,
         (unsigned long long)(uintptr_t)ctx->mapped,
         ctx->mapped == arena ? 1 : 0);
    return 1;
}

static void teardown_t351_vulkan(T351VkCtx *ctx) {
    if (ctx->device) {
        if (ctx->mapped && ctx->memory) vkUnmapMemory(ctx->device, ctx->memory);
        if (ctx->buffer) vkDestroyBuffer(ctx->device, ctx->buffer, NULL);
        if (ctx->memory) vkFreeMemory(ctx->device, ctx->memory, NULL);
        vkDestroyDevice(ctx->device, NULL);
    }
    if (ctx->instance) {
        if (ctx->surface) vkDestroySurfaceKHR(ctx->instance, ctx->surface, NULL);
        vkDestroyInstance(ctx->instance, NULL);
    }
}

int main(void) {
    Thread watchdog;
    int have_watchdog = 0;
    if (R_SUCCEEDED(threadCreate(&watchdog, watchdog_thread, NULL, NULL, 0x4000, 48, -2))) {
        if (R_SUCCEEDED(threadStart(&watchdog))) have_watchdog = 1;
    }

    int sm_ok = 0, mounted = 0;
    if (mkdir("sdmc:/me1", 0777) != 0 && errno != EEXIST) {
        if (R_SUCCEEDED(smInitialize())) {
            sm_ok = 1;
            if (R_SUCCEEDED(fsdevMountSdmc())) mounted = 1;
        }
        mkdir("sdmc:/me1", 0777);
    }

    g_log = fopen("sdmc:/me1/r2-probe.txt", "w");
    if (!g_log) {
        svcOutputDebugString("T3983_OPEN_LOG_FAILED\n", 22);
        __atomic_store_n(&g_probe_done, 1u, __ATOMIC_RELEASE);
        if (have_watchdog) { threadWaitForExit(&watchdog); threadClose(&watchdog); }
        if (mounted) fsdevUnmountDevice("sdmc");
        if (sm_ok) smExit();
        return 1;
    }

    u64 cntfrq = armGetSystemTickFreq();
    probe_log("T3983 R2 PageFault & svcSetMemoryPermission Probe\n");
    probe_log("build=%s %s cntfrq=%llu\n", __DATE__, __TIME__, (unsigned long long)cntfrq);

    int can_ro_a = 0, can_ro_b = 0, can_ro_c = 0;

    /* Phase 1: svcQueryMemory + svcSetMemoryPermission(RO<->RW) for (a), (b), (c) */
    uint8_t *heap_raw = aligned_alloc(0x10000u, 0x80000u);
    uint8_t *page_a = NULL;
    if (!heap_raw) {
        probe_log("[case_a_heap_perm]\nerror=aligned_alloc_failed\n");
    } else {
        memset(heap_raw, 0, 0x80000u);
        page_a = heap_raw + 0x4000u;
        can_ro_a = probe_perm_case("case_a_heap", page_a);
    }

    uint8_t *arena_raw = malloc((size_t)(ARENA_SIZE + ARENA_ALIGN));
    uint8_t *arena = NULL;
    uint8_t *page_b = NULL;
    if (!arena_raw) {
        probe_log("\n[case_b_arena_before_vk_perm]\nerror=malloc_arena_failed\n");
    } else {
        arena = (uint8_t *)(((uintptr_t)arena_raw + ARENA_ALIGN - 1) & ~(uintptr_t)(ARENA_ALIGN - 1));
        page_b = arena + ARENA_TEST_OFF;
        memset(page_b, 0, (size_t)NUM_FAULT_PAGES * PAGE_SIZE_4K);
        can_ro_b = probe_perm_case("case_b_arena_before_vk", page_b);
    }

    T351VkCtx vk;
    memset(&vk, 0, sizeof(vk));
    if (arena) {
        if (setup_t351_vulkan(&vk, arena, ARENA_SIZE)) {
            can_ro_c = probe_perm_case("case_c_arena_after_vk", page_b);
        } else {
            probe_log("\n[case_c_arena_after_vk_perm]\nstatus=SKIPPED reason=t351_vulkan_setup_failed\n");
        }
    } else {
        probe_log("\n[case_c_arena_after_vk_perm]\nstatus=SKIPPED reason=no_arena\n");
    }

    uint8_t *arena_b_raw = malloc((size_t)((8ull << 20) + ARENA_ALIGN));
    uint8_t *page_b_fault = NULL;
    if (arena_b_raw) {
        uint8_t *arena_b = (uint8_t *)(((uintptr_t)arena_b_raw + ARENA_ALIGN - 1) & ~(uintptr_t)(ARENA_ALIGN - 1));
        page_b_fault = arena_b + ARENA_TEST_OFF;
        memset(page_b_fault, 0, (size_t)NUM_FAULT_PAGES * PAGE_SIZE_4K);
    }

    /* Phase 2: Resumable __libnx_exception_entry write-fault tests for RO-capable cases */
    if (can_ro_a) {
        probe_fault_case("case_a_heap", page_a, 1u);
    } else {
        probe_log("\n[case_a_heap_fault]\nstatus=SKIPPED reason=ro_not_supported\n");
    }

    if (can_ro_b && page_b_fault) {
        probe_fault_case("case_b_arena_before_vk", page_b_fault, 2u);
    } else {
        probe_log("\n[case_b_arena_before_vk_fault]\nstatus=SKIPPED reason=ro_not_supported_or_oom\n");
    }

    if (can_ro_c) {
        probe_fault_case("case_c_arena_after_vk", page_b, 3u);
    } else {
        probe_log("\n[case_c_arena_after_vk_fault]\nstatus=SKIPPED reason=ro_or_vk_not_supported\n");
    }

    teardown_t351_vulkan(&vk);
    free(arena_b_raw);
    free(arena_raw);
    free(heap_raw);

    probe_log("\nprobe_status=COMPLETE\n");
    fclose(g_log);
    g_log = NULL;

    __atomic_store_n(&g_probe_done, 1u, __ATOMIC_RELEASE);
    if (have_watchdog) {
        threadWaitForExit(&watchdog);
        threadClose(&watchdog);
    }
    if (mounted) fsdevUnmountDevice("sdmc");
    if (sm_ok) smExit();
    return 0;
}
