// Windows/RTX32 Bink bank_control with:
//   1. --stop-after d00..d11 (keeps pre-scan 12, alias unions, capture init, full written buffer + Y plane readback/hash)
//   2. --external-f952 <dir> selector + native f952 PushData (resource.h:132) + strict non-ordinal binding matcher
//      + SPIR-V OpTypeImage verifier before binding views.
//   3. --dump-input-snapshot <dir> / --load-input-snapshot <dir> for exact pre-dispatch input snapshot capture & replay
//      (plan #361), without altering the default execution path.
// Reuses the verified 511-source oracle library and renderer/replay/me1_replay_ablation.cpp without modifying either.

unsigned e3_subgroup = 32;
bool e3_force_fallback = false;
unsigned e3_stop = 0;
bool e3_native_r8_views = false;

#define main e3_original_replay_main
#include "../e3-windows-bank-20261124-0645/renderer/replay/me1_replay_ablation.cpp"
#undef main

#include "f952_abi_adapter.hpp"
#include <filesystem>

namespace {

void e3_write(const std::string& n, const void* p, size_t bytes) {
    std::ofstream f(n, std::ios::binary);
    f.write(static_cast<const char*>(p), static_cast<std::streamsize>(bytes));
    f.close();
    if (!f) throw std::runtime_error("dump write failed: " + n);
}

std::vector<uint8_t> e3_read_bytes(const std::filesystem::path& p) {
    std::ifstream in(p, std::ios::binary | std::ios::ate);
    if (!in) throw std::runtime_error("cannot open binary file: " + p.string());
    const std::streamoff sz = in.tellg();
    if (sz < 0) throw std::runtime_error("cannot stat binary file: " + p.string());
    std::vector<uint8_t> out(static_cast<size_t>(sz));
    in.seekg(0, std::ios::beg);
    if (sz > 0 && !in.read(reinterpret_cast<char*>(out.data()), sz)) {
        throw std::runtime_error("cannot read binary file: " + p.string());
    }
    return out;
}

// Standard FIPS 180-4 SHA-256 (big-endian message schedule) so resources.tsv and
// snapshot manifests match Python hashlib.sha256 / sha256sum byte-for-byte.
std::string e3_fips_sha256_hex(const void* data, size_t len) {
    static constexpr uint32_t k[64] = {
        0x428a2f98u, 0x71374491u, 0xb5c0fbcfu, 0xe9b5dba5u, 0x3956c25bu, 0x59f111f1u, 0x923f82a4u, 0xab1c5ed5u,
        0xd807aa98u, 0x12835b01u, 0x243185beu, 0x550c7dc3u, 0x72be5d74u, 0x80deb1feu, 0x9bdc06a7u, 0xc19bf174u,
        0xe49b69c1u, 0xefbe4786u, 0x0fc19dc6u, 0x240ca1ccu, 0x2de92c6fu, 0x4a7484aau, 0x5cb0a9dcu, 0x76f988dau,
        0x983e5152u, 0xa831c66du, 0xb00327c8u, 0xbf597fc7u, 0xc6e00bf3u, 0xd5a79147u, 0x06ca6351u, 0x14292967u,
        0x27b70a85u, 0x2e1b2138u, 0x4d2c6dfcu, 0x53380d13u, 0x650a7354u, 0x766a0abbu, 0x81c2c92eu, 0x92722c85u,
        0xa2bfe8a1u, 0xa81a664bu, 0xc24b8b70u, 0xc76c51a3u, 0xd192e819u, 0xd6990624u, 0xf40e3585u, 0x106aa070u,
        0x19a4c116u, 0x1e376c08u, 0x2748774cu, 0x34b0bcb5u, 0x391c0cb3u, 0x4ed8aa4au, 0x5b9cca4fu, 0x682e6ff3u,
        0x748f82eeu, 0x78a5636fu, 0x84c87814u, 0x8cc70208u, 0x90befffau, 0xa4506cebu, 0xbef9a3f7u, 0xc67178f2u};
    uint32_t st[8] = {0x6a09e667u, 0xbb67ae85u, 0x3c6ef372u, 0xa54ff53au,
                      0x510e527fu, 0x9b05688cu, 0x1f83d9abu, 0x5be0cd19u};
    auto rotr = [](uint32_t x, unsigned n) { return (x >> n) | (x << (32 - n)); };
    auto process = [&](const uint8_t* p) {
        uint32_t w[64];
        for (int i = 0; i < 16; ++i) {
            w[i] = (uint32_t(p[i * 4 + 0]) << 24) | (uint32_t(p[i * 4 + 1]) << 16) |
                   (uint32_t(p[i * 4 + 2]) << 8) | uint32_t(p[i * 4 + 3]);
        }
        for (int i = 16; i < 64; ++i) {
            const uint32_t s0 = rotr(w[i - 15], 7) ^ rotr(w[i - 15], 18) ^ (w[i - 15] >> 3);
            const uint32_t s1 = rotr(w[i - 2], 17) ^ rotr(w[i - 2], 19) ^ (w[i - 2] >> 10);
            w[i] = w[i - 16] + s0 + w[i - 7] + s1;
        }
        uint32_t a = st[0], b = st[1], c = st[2], d = st[3], e = st[4], f = st[5], g = st[6], h = st[7];
        for (int i = 0; i < 64; ++i) {
            const uint32_t S1 = rotr(e, 6) ^ rotr(e, 11) ^ rotr(e, 25);
            const uint32_t ch = (e & f) ^ ((~e) & g);
            const uint32_t t1 = h + S1 + ch + k[i] + w[i];
            const uint32_t S0 = rotr(a, 2) ^ rotr(a, 13) ^ rotr(a, 22);
            const uint32_t maj = (a & b) ^ (a & c) ^ (b & c);
            const uint32_t t2 = S0 + maj;
            h = g; g = f; f = e; e = d + t1; d = c; c = b; b = a; a = t1 + t2;
        }
        st[0] += a; st[1] += b; st[2] += c; st[3] += d; st[4] += e; st[5] += f; st[6] += g; st[7] += h;
    };
    const uint8_t* p = static_cast<const uint8_t*>(data);
    size_t rem = len;
    while (rem >= 64) { process(p); p += 64; rem -= 64; }
    uint8_t tail[128]{};
    if (rem) std::memcpy(tail, p, rem);
    tail[rem] = 0x80;
    const size_t total = (rem < 56) ? 64 : 128;
    const uint64_t bits = static_cast<uint64_t>(len) * 8;
    for (int i = 0; i < 8; ++i) tail[total - 8 + i] = static_cast<uint8_t>(bits >> (56 - 8 * i));
    for (size_t off = 0; off < total; off += 64) process(tail + off);
    std::ostringstream os;
    os << std::hex << std::setfill('0');
    for (int i = 0; i < 8; ++i) os << std::setw(8) << st[i];
    return os.str();
}

std::string e3_read_text(const std::filesystem::path& p) {
    std::ifstream in(p, std::ios::binary);
    if (!in) throw std::runtime_error("cannot open text file: " + p.string());
    std::ostringstream ss;
    ss << in.rdbuf();
    return ss.str();
}

std::vector<uint32_t> e3_read_spirv(const std::filesystem::path& p) {
    std::ifstream in(p, std::ios::binary | std::ios::ate);
    if (!in) throw std::runtime_error("cannot open SPIR-V file: " + p.string());
    const std::streamoff sz = in.tellg();
    if (sz <= 0 || (sz % 4) != 0) throw std::runtime_error("invalid SPIR-V size: " + p.string());
    std::vector<uint32_t> words(static_cast<size_t>(sz / 4));
    in.seekg(0, std::ios::beg);
    if (!in.read(reinterpret_cast<char*>(words.data()), sz)) {
        throw std::runtime_error("cannot read SPIR-V file: " + p.string());
    }
    return words;
}

unsigned parse_dispatch_tag(const std::string& s) {
    std::string t = s;
    if (!t.empty() && (t[0] == 'd' || t[0] == 'D')) t = t.substr(1);
    size_t idx = 0;
    unsigned v = static_cast<unsigned>(std::stoul(t, &idx, 10));
    if (idx != t.size() || v > 11u) {
        throw std::runtime_error("dispatch tag must be d00..d11 (got " + s + ")");
    }
    return v;
}

std::string dispatch_tag_2d(unsigned d) {
    std::ostringstream os;
    os << 'd' << std::setw(2) << std::setfill('0') << d;
    return os.str();
}

// Helper: submit a recorded command buffer, wait for idle, and free it.
void e3_submit_and_wait(VkContext& ctx, VkCommandBuffer cmd) {
    VkMemoryBarrier mb{VK_STRUCTURE_TYPE_MEMORY_BARRIER};
    mb.srcAccessMask = VK_ACCESS_SHADER_WRITE_BIT | VK_ACCESS_TRANSFER_WRITE_BIT;
    mb.dstAccessMask = VK_ACCESS_HOST_READ_BIT | VK_ACCESS_SHADER_READ_BIT | VK_ACCESS_TRANSFER_READ_BIT;
    vkCmdPipelineBarrier(cmd, VK_PIPELINE_STAGE_COMPUTE_SHADER_BIT | VK_PIPELINE_STAGE_TRANSFER_BIT,
                         VK_PIPELINE_STAGE_HOST_BIT | VK_PIPELINE_STAGE_COMPUTE_SHADER_BIT | VK_PIPELINE_STAGE_TRANSFER_BIT,
                         0, 1, &mb, 0, nullptr, 0, nullptr);
    vk_check(vkEndCommandBuffer(cmd), "vkEndCommandBuffer");
    VkSubmitInfo si{VK_STRUCTURE_TYPE_SUBMIT_INFO};
    si.commandBufferCount = 1;
    si.pCommandBuffers = &cmd;
    vk_check(vkQueueSubmit(ctx.queue, 1, &si, VK_NULL_HANDLE), "vkQueueSubmit");
    vk_check(vkQueueWaitIdle(ctx.queue), "vkQueueWaitIdle");
    vkFreeCommandBuffers(ctx.device, ctx.command_pool, 1, &cmd);
}

VkCommandBuffer e3_begin_cmd(VkContext& ctx) {
    VkCommandBuffer cmd{};
    VkCommandBufferAllocateInfo ai{VK_STRUCTURE_TYPE_COMMAND_BUFFER_ALLOCATE_INFO};
    ai.commandPool = ctx.command_pool;
    ai.level = VK_COMMAND_BUFFER_LEVEL_PRIMARY;
    ai.commandBufferCount = 1;
    vk_check(vkAllocateCommandBuffers(ctx.device, &ai, &cmd), "vkAllocateCommandBuffers");
    VkCommandBufferBeginInfo bi{VK_STRUCTURE_TYPE_COMMAND_BUFFER_BEGIN_INFO};
    bi.flags = VK_COMMAND_BUFFER_USAGE_ONE_TIME_SUBMIT_BIT;
    vk_check(vkBeginCommandBuffer(cmd, &bi), "vkBeginCommandBuffer");
    return cmd;
}

// Vulkan 1.3 device creation identical to create_vk_context(), plus f952 profile features
// supported by RTX 2080 Ti (notably VK_KHR_workgroup_memory_explicit_layout for SPV_KHR_workgroup_memory_explicit_layout).
void create_vk_context_f952(VkContext& c) {
    VkApplicationInfo app{VK_STRUCTURE_TYPE_APPLICATION_INFO};
    app.pApplicationName = "me1_replay_f952";
    app.pEngineName = "me1-sw2";
    app.apiVersion = VK_API_VERSION_1_3;
    VkInstanceCreateInfo instance_info{VK_STRUCTURE_TYPE_INSTANCE_CREATE_INFO};
    instance_info.pApplicationInfo = &app;
    vk_check(vkCreateInstance(&instance_info, nullptr, &c.instance), "vkCreateInstance");

    uint32_t physical_count = 0;
    vk_check(vkEnumeratePhysicalDevices(c.instance, &physical_count, nullptr), "vkEnumeratePhysicalDevices(count)");
    if (physical_count == 0) throw std::runtime_error("no Vulkan physical device");
    std::vector<VkPhysicalDevice> physical_devices(physical_count);
    vk_check(vkEnumeratePhysicalDevices(c.instance, &physical_count, physical_devices.data()), "vkEnumeratePhysicalDevices");
    for (VkPhysicalDevice candidate : physical_devices) {
        uint32_t family_count = 0;
        vkGetPhysicalDeviceQueueFamilyProperties(candidate, &family_count, nullptr);
        std::vector<VkQueueFamilyProperties> families(family_count);
        vkGetPhysicalDeviceQueueFamilyProperties(candidate, &family_count, families.data());
        for (uint32_t i = 0; i < family_count; ++i) {
            if (families[i].queueCount && (families[i].queueFlags & VK_QUEUE_GRAPHICS_BIT)) {
                c.physical = candidate;
                c.queue_family = i;
                break;
            }
        }
        if (c.physical) break;
    }
    if (!c.physical) throw std::runtime_error("no Vulkan graphics queue");

    const float priority = 1.0f;
    VkDeviceQueueCreateInfo queue_info{VK_STRUCTURE_TYPE_DEVICE_QUEUE_CREATE_INFO};
    queue_info.queueFamilyIndex = c.queue_family;
    queue_info.queueCount = 1;
    queue_info.pQueuePriorities = &priority;

    VkPhysicalDeviceVulkan11Features supported11{VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_VULKAN_1_1_FEATURES};
    VkPhysicalDeviceVulkan12Features supported12{VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_VULKAN_1_2_FEATURES};
    VkPhysicalDeviceVulkan13Features supported13{VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_VULKAN_1_3_FEATURES};
    VkPhysicalDeviceFeatures2 supported2{VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_FEATURES_2};
    supported2.pNext = &supported11;
    supported11.pNext = &supported12;
    supported12.pNext = &supported13;
    vkGetPhysicalDeviceFeatures2(c.physical, &supported2);

    VkPhysicalDeviceFeatures enabled_features{};
    enabled_features.robustBufferAccess = supported2.features.robustBufferAccess;
    enabled_features.shaderInt16 = supported2.features.shaderInt16;
    enabled_features.shaderInt64 = supported2.features.shaderInt64;
    enabled_features.shaderFloat64 = supported2.features.shaderFloat64;
    enabled_features.textureCompressionBC = supported2.features.textureCompressionBC;
    enabled_features.shaderImageGatherExtended = supported2.features.shaderImageGatherExtended;
    enabled_features.sampleRateShading = supported2.features.sampleRateShading;
    enabled_features.shaderStorageImageReadWithoutFormat = supported2.features.shaderStorageImageReadWithoutFormat;
    enabled_features.shaderStorageImageWriteWithoutFormat = supported2.features.shaderStorageImageWriteWithoutFormat;

    VkPhysicalDeviceVulkan11Features enabled11{VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_VULKAN_1_1_FEATURES};
    enabled11.storageBuffer16BitAccess = supported11.storageBuffer16BitAccess;
    enabled11.shaderDrawParameters = supported11.shaderDrawParameters;

    VkPhysicalDeviceVulkan12Features enabled12{VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_VULKAN_1_2_FEATURES};
    enabled12.shaderInt8 = supported12.shaderInt8;
    enabled12.shaderFloat16 = supported12.shaderFloat16;
    enabled12.storageBuffer8BitAccess = supported12.storageBuffer8BitAccess;
    enabled12.scalarBlockLayout = supported12.scalarBlockLayout;
    enabled12.shaderBufferInt64Atomics = supported12.shaderBufferInt64Atomics;
    enabled12.shaderSharedInt64Atomics = supported12.shaderSharedInt64Atomics;
    c.gpu_detile_ok = supported12.scalarBlockLayout == VK_TRUE;
    c.sbuf8 = supported12.storageBuffer8BitAccess == VK_TRUE;
    c.sbuf16 = supported11.storageBuffer16BitAccess == VK_TRUE;

    VkPhysicalDeviceVulkan13Features enabled13{VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_VULKAN_1_3_FEATURES};
    enabled13.dynamicRendering = supported13.dynamicRendering;
    enabled13.robustImageAccess = supported13.robustImageAccess;
    c.dynamic_rendering = supported13.dynamicRendering == VK_TRUE;

    uint32_t ext_count = 0;
    vkEnumerateDeviceExtensionProperties(c.physical, nullptr, &ext_count, nullptr);
    std::vector<VkExtensionProperties> exts(ext_count);
    vkEnumerateDeviceExtensionProperties(c.physical, nullptr, &ext_count, exts.data());
    bool image_robust = false, barycentric = false, wg_explicit = false;
    for (const auto& e : exts) {
        if (std::strcmp(e.extensionName, VK_EXT_IMAGE_ROBUSTNESS_EXTENSION_NAME) == 0) image_robust = true;
        if (std::strcmp(e.extensionName, VK_KHR_FRAGMENT_SHADER_BARYCENTRIC_EXTENSION_NAME) == 0) barycentric = true;
        if (std::strcmp(e.extensionName, VK_KHR_WORKGROUP_MEMORY_EXPLICIT_LAYOUT_EXTENSION_NAME) == 0) wg_explicit = true;
    }

    std::vector<const char*> device_extensions;
    if (image_robust) device_extensions.push_back(VK_EXT_IMAGE_ROBUSTNESS_EXTENSION_NAME);

    VkPhysicalDeviceFragmentShaderBarycentricFeaturesKHR enabled_bary{
        VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_FRAGMENT_SHADER_BARYCENTRIC_FEATURES_KHR};
    if (barycentric) {
        VkPhysicalDeviceFragmentShaderBarycentricFeaturesKHR sb{
            VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_FRAGMENT_SHADER_BARYCENTRIC_FEATURES_KHR};
        VkPhysicalDeviceFeatures2 q{VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_FEATURES_2};
        q.pNext = &sb;
        vkGetPhysicalDeviceFeatures2(c.physical, &q);
        enabled_bary.fragmentShaderBarycentric = sb.fragmentShaderBarycentric;
        barycentric = sb.fragmentShaderBarycentric == VK_TRUE;
        if (barycentric) device_extensions.push_back(VK_KHR_FRAGMENT_SHADER_BARYCENTRIC_EXTENSION_NAME);
    }

    VkPhysicalDeviceWorkgroupMemoryExplicitLayoutFeaturesKHR enabled_wg{
        VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_WORKGROUP_MEMORY_EXPLICIT_LAYOUT_FEATURES_KHR};
    if (wg_explicit) {
        VkPhysicalDeviceWorkgroupMemoryExplicitLayoutFeaturesKHR swg{
            VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_WORKGROUP_MEMORY_EXPLICIT_LAYOUT_FEATURES_KHR};
        VkPhysicalDeviceFeatures2 q{VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_FEATURES_2};
        q.pNext = &swg;
        vkGetPhysicalDeviceFeatures2(c.physical, &q);
        enabled_wg.workgroupMemoryExplicitLayout = swg.workgroupMemoryExplicitLayout;
        enabled_wg.workgroupMemoryExplicitLayoutScalarBlockLayout = swg.workgroupMemoryExplicitLayoutScalarBlockLayout;
        enabled_wg.workgroupMemoryExplicitLayout8BitAccess = swg.workgroupMemoryExplicitLayout8BitAccess;
        enabled_wg.workgroupMemoryExplicitLayout16BitAccess = swg.workgroupMemoryExplicitLayout16BitAccess;
        wg_explicit = swg.workgroupMemoryExplicitLayout == VK_TRUE;
        if (wg_explicit) device_extensions.push_back(VK_KHR_WORKGROUP_MEMORY_EXPLICIT_LAYOUT_EXTENSION_NAME);
    }

    VkDeviceCreateInfo device_info{VK_STRUCTURE_TYPE_DEVICE_CREATE_INFO};
    device_info.queueCreateInfoCount = 1;
    device_info.pQueueCreateInfos = &queue_info;
    device_info.pEnabledFeatures = &enabled_features;
    device_info.pNext = &enabled11;
    enabled11.pNext = &enabled12;
    enabled12.pNext = &enabled13;
    void** chain_tail = &enabled13.pNext;
    if (barycentric) { *chain_tail = &enabled_bary; chain_tail = &enabled_bary.pNext; }
    if (wg_explicit) { *chain_tail = &enabled_wg; chain_tail = &enabled_wg.pNext; }
    device_info.enabledExtensionCount = static_cast<uint32_t>(device_extensions.size());
    device_info.ppEnabledExtensionNames = device_extensions.empty() ? nullptr : device_extensions.data();
    vk_check(vkCreateDevice(c.physical, &device_info, nullptr, &c.device), "vkCreateDevice");
    vkGetDeviceQueue(c.device, c.queue_family, 0, &c.queue);

    VkCommandPoolCreateInfo pool_info{VK_STRUCTURE_TYPE_COMMAND_POOL_CREATE_INFO};
    pool_info.queueFamilyIndex = c.queue_family;
    pool_info.flags = VK_COMMAND_POOL_CREATE_RESET_COMMAND_BUFFER_BIT;
    vk_check(vkCreateCommandPool(c.device, &pool_info, nullptr, &c.command_pool), "vkCreateCommandPool");
    c.pipeline_cache = VK_NULL_HANDLE;
    c.ready = true;
    ++c.creations;
    std::cout << "  wg_explicit_layout=" << (wg_explicit ? 1 : 0)
              << " wg16=" << static_cast<int>(enabled_wg.workgroupMemoryExplicitLayout16BitAccess)
              << " wg8=" << static_cast<int>(enabled_wg.workgroupMemoryExplicitLayout8BitAccess) << "\n";
    std::cout << "VK_DEVICE_CREATED #" << c.creations << std::endl;
}

// Upload pre-expanded RGBA32_UINT raw texels into a newly created VkImage and transition to GENERAL.
void e3_upload_raw_image_snapshot(VkDevice device, VkPhysicalDevice physical, VkCommandBuffer command,
                                  const VkImageResource& img, uint32_t width, uint32_t height,
                                  const std::vector<uint8_t>& raw_bytes, ComputePassResources& res) {
    const VkDeviceSize expect = static_cast<VkDeviceSize>(width) * height * 16;
    if (raw_bytes.size() != expect) {
        throw std::runtime_error("snapshot image raw byte size mismatch");
    }
    auto staging = make_uploaded_buffer(device, physical, raw_bytes.data(), raw_bytes.size(),
                                        VK_BUFFER_USAGE_TRANSFER_SRC_BIT);
    res.buffers.push_back(staging);
    VkImageMemoryBarrier before{VK_STRUCTURE_TYPE_IMAGE_MEMORY_BARRIER};
    before.oldLayout = VK_IMAGE_LAYOUT_UNDEFINED;
    before.newLayout = VK_IMAGE_LAYOUT_TRANSFER_DST_OPTIMAL;
    before.dstAccessMask = VK_ACCESS_TRANSFER_WRITE_BIT;
    before.image = img.image;
    before.subresourceRange = {VK_IMAGE_ASPECT_COLOR_BIT, 0, 1, 0, 1};
    vkCmdPipelineBarrier(command, VK_PIPELINE_STAGE_TOP_OF_PIPE_BIT, VK_PIPELINE_STAGE_TRANSFER_BIT,
                         0, 0, nullptr, 0, nullptr, 1, &before);
    VkBufferImageCopy copy{};
    copy.imageSubresource.aspectMask = VK_IMAGE_ASPECT_COLOR_BIT;
    copy.imageSubresource.layerCount = 1;
    copy.imageExtent = {width, height, 1};
    vkCmdCopyBufferToImage(command, staging.buffer, img.image, VK_IMAGE_LAYOUT_TRANSFER_DST_OPTIMAL, 1, &copy);
    VkImageMemoryBarrier after = before;
    after.oldLayout = VK_IMAGE_LAYOUT_TRANSFER_DST_OPTIMAL;
    after.newLayout = VK_IMAGE_LAYOUT_GENERAL;
    after.srcAccessMask = VK_ACCESS_TRANSFER_WRITE_BIT;
    after.dstAccessMask = VK_ACCESS_SHADER_READ_BIT | VK_ACCESS_SHADER_WRITE_BIT;
    vkCmdPipelineBarrier(command, VK_PIPELINE_STAGE_TRANSFER_BIT, VK_PIPELINE_STAGE_COMPUTE_SHADER_BIT,
                         0, 0, nullptr, 0, nullptr, 1, &after);
}

// Initialize a native VK_FORMAT_R8_UINT or VK_FORMAT_R8G8_UINT image from captured guest bytes
// using the exact same GPU detiler stripes as e3_initialize_image(), without widening to RGBA32_UINT.
void e3_initialize_image_native(VkDevice device, VkPhysicalDevice physical, VkCommandBuffer command,
                                const Capture& cap, const gcn_image_desc& desc,
                                const VkImageResource& img, ComputePassResources& res) {
    if (!e3_active_ctx || desc.type != 9 || desc.num_format != 4 ||
        (desc.data_format != 1 && desc.data_format != 3) || !desc.width || !desc.height || desc.pitch < desc.width) {
        throw std::runtime_error("native captured image shape/format unsupported");
    }
    const uint32_t channels = desc.data_format == 1 ? 1u : 2u;
    DetileGeometry g{};
    g.tile_mode = desc.tiling_index;
    g.bpp = channels;
    g.pitch = desc.pitch;
    g.padded_h = (desc.height + 7u) & ~7u;
    g.out_bytes = size_t(desc.pitch) * desc.height * channels;
    g.in_bytes = size_t(desc.pitch) * g.padded_h * channels;
    if (desc.tiling_index == 8 || desc.tiling_index == 31) {
        g.padded_h = desc.height;
        g.in_bytes = g.out_bytes;
    } else if (desc.tiling_index == 13) {
        g.needed = true;
    } else {
        throw std::runtime_error("native captured image tile mode unsupported");
    }
    auto bytes = cap.read(desc.base_address, g.in_bytes);
    if (bytes.size() != g.in_bytes) throw std::runtime_error("native captured tiled image incomplete");
    const auto captured_hash = e3_fips_sha256_hex(bytes.data(), bytes.size());
    if (g.needed) {
        VkPhysicalDeviceProperties props{};
        vkGetPhysicalDeviceProperties(physical, &props);
        const uint64_t max_rows = (uint64_t(props.limits.maxComputeWorkGroupCount[0]) * 64 / g.pitch) & ~7ull;
        if (!max_rows) throw std::runtime_error("native detiler stripe cannot fit dispatch limit");
        for (uint64_t row = 0; row < g.padded_h;) {
            const uint32_t rows = uint32_t(std::min<uint64_t>(max_rows, g.padded_h - row));
            DetileGeometry stripe = g;
            stripe.padded_h = rows;
            stripe.in_bytes = size_t(g.pitch) * rows * g.bpp;
            stripe.out_bytes = stripe.in_bytes;
            const size_t offset = size_t(row) * g.pitch * g.bpp;
            std::vector<uint8_t> part(bytes.begin() + offset, bytes.begin() + offset + stripe.in_bytes);
            if (!gpu_tiling_run(*e3_active_ctx, stripe, false, part))
                throw std::runtime_error("existing GPU detiler rejected native stripe");
            std::copy(part.begin(), part.end(), bytes.begin() + offset);
            row += rows;
        }
    }
    std::vector<uint8_t> packed(size_t(desc.width) * desc.height * channels);
    for (uint32_t y = 0; y < desc.height; ++y) {
        std::memcpy(packed.data() + size_t(y) * desc.width * channels,
                    bytes.data() + size_t(y) * desc.pitch * channels,
                    size_t(desc.width) * channels);
    }
    auto staging = make_uploaded_buffer(device, physical, packed.data(), packed.size(),
                                        VK_BUFFER_USAGE_TRANSFER_SRC_BIT);
    res.buffers.push_back(staging);
    VkImageMemoryBarrier before{VK_STRUCTURE_TYPE_IMAGE_MEMORY_BARRIER};
    before.oldLayout = VK_IMAGE_LAYOUT_UNDEFINED;
    before.newLayout = VK_IMAGE_LAYOUT_TRANSFER_DST_OPTIMAL;
    before.dstAccessMask = VK_ACCESS_TRANSFER_WRITE_BIT;
    before.image = img.image;
    before.subresourceRange = {VK_IMAGE_ASPECT_COLOR_BIT, 0, 1, 0, 1};
    vkCmdPipelineBarrier(command, VK_PIPELINE_STAGE_TOP_OF_PIPE_BIT, VK_PIPELINE_STAGE_TRANSFER_BIT,
                         0, 0, nullptr, 0, nullptr, 1, &before);
    VkBufferImageCopy copy{};
    copy.imageSubresource.aspectMask = VK_IMAGE_ASPECT_COLOR_BIT;
    copy.imageSubresource.layerCount = 1;
    copy.imageExtent = {desc.width, desc.height, 1};
    vkCmdCopyBufferToImage(command, staging.buffer, img.image, VK_IMAGE_LAYOUT_TRANSFER_DST_OPTIMAL, 1, &copy);
    VkImageMemoryBarrier after = before;
    after.oldLayout = VK_IMAGE_LAYOUT_TRANSFER_DST_OPTIMAL;
    after.newLayout = VK_IMAGE_LAYOUT_GENERAL;
    after.srcAccessMask = VK_ACCESS_TRANSFER_WRITE_BIT;
    after.dstAccessMask = VK_ACCESS_SHADER_READ_BIT | VK_ACCESS_SHADER_WRITE_BIT;
    vkCmdPipelineBarrier(command, VK_PIPELINE_STAGE_TRANSFER_BIT, VK_PIPELINE_STAGE_COMPUTE_SHADER_BIT,
                         0, 0, nullptr, 0, nullptr, 1, &after);
    std::cout << "E3_IMAGE_INIT_NATIVE base=" << desc.base_address << " width=" << desc.width
              << " height=" << desc.height << " pitch=" << desc.pitch << " channels=" << channels
              << " captured_bytes=" << g.in_bytes << " sha256=" << captured_hash << "\n";
}

std::vector<uint8_t> e3_read_native_uint_image(VkDevice device, VkPhysicalDevice physical,
                                               VkQueue queue, VkCommandPool command_pool,
                                               const CsStorageOutput& output, uint32_t channels) {
    const VkDeviceSize byte_count = static_cast<VkDeviceSize>(output.width) * output.height * channels;
    VkBufferResource staging = make_buffer(device, physical, byte_count,
                                           VK_BUFFER_USAGE_TRANSFER_DST_BIT,
                                           VK_MEMORY_PROPERTY_HOST_VISIBLE_BIT | VK_MEMORY_PROPERTY_HOST_COHERENT_BIT);
    VkCommandBuffer command = VK_NULL_HANDLE;
    try {
        VkCommandBufferAllocateInfo ai{VK_STRUCTURE_TYPE_COMMAND_BUFFER_ALLOCATE_INFO};
        ai.commandPool = command_pool;
        ai.level = VK_COMMAND_BUFFER_LEVEL_PRIMARY;
        ai.commandBufferCount = 1;
        vk_check(vkAllocateCommandBuffers(device, &ai, &command), "vkAllocateCommandBuffers(native readback)");
        VkCommandBufferBeginInfo bi{VK_STRUCTURE_TYPE_COMMAND_BUFFER_BEGIN_INFO};
        bi.flags = VK_COMMAND_BUFFER_USAGE_ONE_TIME_SUBMIT_BIT;
        vk_check(vkBeginCommandBuffer(command, &bi), "vkBeginCommandBuffer(native readback)");
        VkImageMemoryBarrier before{VK_STRUCTURE_TYPE_IMAGE_MEMORY_BARRIER};
        before.srcAccessMask = VK_ACCESS_SHADER_WRITE_BIT;
        before.dstAccessMask = VK_ACCESS_TRANSFER_READ_BIT;
        before.oldLayout = VK_IMAGE_LAYOUT_GENERAL;
        before.newLayout = VK_IMAGE_LAYOUT_TRANSFER_SRC_OPTIMAL;
        before.image = output.image.image;
        before.subresourceRange = {VK_IMAGE_ASPECT_COLOR_BIT, 0, 1, 0, 1};
        vkCmdPipelineBarrier(command, VK_PIPELINE_STAGE_COMPUTE_SHADER_BIT, VK_PIPELINE_STAGE_TRANSFER_BIT,
                             0, 0, nullptr, 0, nullptr, 1, &before);
        VkBufferImageCopy copy{};
        copy.bufferRowLength = output.width;
        copy.bufferImageHeight = output.height;
        copy.imageSubresource.aspectMask = VK_IMAGE_ASPECT_COLOR_BIT;
        copy.imageSubresource.layerCount = 1;
        copy.imageExtent = {output.width, output.height, 1};
        vkCmdCopyImageToBuffer(command, output.image.image, VK_IMAGE_LAYOUT_TRANSFER_SRC_OPTIMAL,
                               staging.buffer, 1, &copy);
        VkImageMemoryBarrier after = before;
        after.srcAccessMask = VK_ACCESS_TRANSFER_READ_BIT;
        after.dstAccessMask = VK_ACCESS_SHADER_READ_BIT | VK_ACCESS_SHADER_WRITE_BIT;
        after.oldLayout = VK_IMAGE_LAYOUT_TRANSFER_SRC_OPTIMAL;
        after.newLayout = VK_IMAGE_LAYOUT_GENERAL;
        vkCmdPipelineBarrier(command, VK_PIPELINE_STAGE_TRANSFER_BIT, VK_PIPELINE_STAGE_COMPUTE_SHADER_BIT,
                             0, 0, nullptr, 0, nullptr, 1, &after);
        vk_check(vkEndCommandBuffer(command), "vkEndCommandBuffer(native readback)");
        VkSubmitInfo submit{VK_STRUCTURE_TYPE_SUBMIT_INFO};
        submit.commandBufferCount = 1;
        submit.pCommandBuffers = &command;
        vk_check(vkQueueSubmit(queue, 1, &submit, VK_NULL_HANDLE), "vkQueueSubmit(native readback)");
        vk_check(vkQueueWaitIdle(queue), "vkQueueWaitIdle(native readback)");
        void* mapped = nullptr;
        vk_check(vkMapMemory(device, staging.memory, 0, byte_count, 0, &mapped), "vkMapMemory(native readback)");
        std::vector<uint8_t> out(static_cast<size_t>(byte_count));
        std::memcpy(out.data(), mapped, static_cast<size_t>(byte_count));
        vkUnmapMemory(device, staging.memory);
        vkFreeCommandBuffers(device, command_pool, 1, &command);
        vkDestroyBuffer(device, staging.buffer, nullptr);
        vkFreeMemory(device, staging.memory, nullptr);
        return out;
    } catch (...) {
        if (command) vkFreeCommandBuffers(device, command_pool, 1, &command);
        if (staging.buffer) vkDestroyBuffer(device, staging.buffer, nullptr);
        if (staging.memory) vkFreeMemory(device, staging.memory, nullptr);
        throw;
    }
}

// Pre-scan all 12 dispatches and upload merged guest buffer unions from capture.
void e3_prescan_12_and_upload_unions(VkDevice device, VkPhysicalDevice physical,
                                     const std::vector<ComputeShader>& compute,
                                     const std::vector<DispatchSnapshot>& dispatches,
                                     const Capture& cap, ComputePassResources& res) {
    constexpr VkDeviceSize kMaxComputeBuffer = 256ull * 1024ull * 1024ull;
    VkPhysicalDeviceProperties push_props{};
    vkGetPhysicalDeviceProperties(physical, &push_props);
    const uint64_t align = push_props.limits.minStorageBufferOffsetAlignment;
    if (!align || (align & (align - 1))) throw std::runtime_error("invalid SSBO alignment");

    std::vector<std::pair<uint64_t, uint64_t>> intervals;
    const uint32_t n = static_cast<uint32_t>(dispatches.size());
    for (uint32_t d = 0; d < n; ++d) {
        const auto& cs = compute.at(d);
        std::vector<uint32_t> fb(std::max<size_t>(cs.info.flatbuf_size_dw, 16), 0);
        if (!gcn_shader_build_flatbuf(cs.handle, dispatches[d].user_data, capture_read_guest,
                                      const_cast<Capture*>(&cap), fb.data(), fb.size())) {
            throw std::runtime_error("pre-scan flatbuf unresolved");
        }
        for (size_t b = 0; b < cs.buffers.size(); ++b) {
            if (cs.buffers[b].type == GCN_BUFFER_FLATBUF) continue;
            if (cs.buffers[b].type != GCN_BUFFER_GUEST) throw std::runtime_error("unsupported compute buffer kind");
            uint32_t sharp[4]{};
            gcn_buffer_desc bd{};
            if (!gcn_shader_fetch_buffer_sharp(cs.handle, uint32_t(b), fb.data(), cs.code_addr, sharp)) {
                throw std::runtime_error("pre-scan buffer sharp unresolved");
            }
            gcn_decode_buffer(sharp, &bd);
            if (!bd.valid || !bd.base_address || !bd.size_bytes || bd.size_bytes > kMaxComputeBuffer ||
                bd.base_address > UINT64_MAX - bd.size_bytes) {
                throw std::runtime_error("invalid/incomplete buffer descriptor");
            }
            intervals.emplace_back(bd.base_address & ~(align - 1), bd.base_address + bd.size_bytes);
        }
    }
    std::sort(intervals.begin(), intervals.end());
    std::vector<std::pair<uint64_t, uint64_t>> merged;
    for (auto v : intervals) {
        if (!merged.empty() && v.first < merged.back().second)
            merged.back().second = std::max(merged.back().second, v.second);
        else
            merged.push_back(v);
    }
    for (auto [begin, end] : merged) {
        if (end <= begin || end - begin > kMaxComputeBuffer)
            throw std::runtime_error("merged buffer range unsupported");
        const auto guest = cap.read(begin, end - begin);
        if (guest.size() != end - begin) throw std::runtime_error("merged capture range incomplete");
        auto buf = make_uploaded_buffer(device, physical, guest.data(), guest.size(),
                                        VK_BUFFER_USAGE_STORAGE_BUFFER_BIT);
        res.buffers.push_back(buf);
        res.shared_buffers[begin] = {buf, guest.size()};
        std::cout << "E3_UNION base=" << begin << " bytes=" << guest.size()
                  << " alignment=" << align << " sha256="
                  << e3_fips_sha256_hex(guest.data(), guest.size()) << "\n";
    }
}

void e3_ensure_descriptor_pool(VkDevice device, uint32_t n, ComputePassResources& res) {
    if (res.pool != VK_NULL_HANDLE) return;
    VkDescriptorPoolSize pool_sizes[4] = {
        {VK_DESCRIPTOR_TYPE_STORAGE_BUFFER, 64 * n},
        {VK_DESCRIPTOR_TYPE_SAMPLED_IMAGE, 16 * n},
        {VK_DESCRIPTOR_TYPE_STORAGE_IMAGE, 16 * n},
        {VK_DESCRIPTOR_TYPE_SAMPLER, 16 * n},
    };
    VkDescriptorPoolCreateInfo dpi{VK_STRUCTURE_TYPE_DESCRIPTOR_POOL_CREATE_INFO};
    dpi.maxSets = n;
    dpi.poolSizeCount = 4;
    dpi.pPoolSizes = pool_sizes;
    vk_check(vkCreateDescriptorPool(device, &dpi, nullptr, &res.pool), "vkCreateDescriptorPool(CS-f952)");
}

// Initialize any images referenced by dispatch `d` that are not yet in `res.shared_images`
// (used before dumping the pre-dispatch snapshot so all input images exist in GENERAL layout).
void e3_init_dispatch_images_from_capture(VkDevice device, VkPhysicalDevice physical, VkCommandBuffer command,
                                          const ComputeShader& cs, const DispatchSnapshot& snap,
                                          const Capture& cap, ComputePassResources& res) {
    std::vector<uint32_t> flatbuf(std::max<size_t>(cs.info.flatbuf_size_dw, 16), 0);
    if (!gcn_shader_build_flatbuf(cs.handle, snap.user_data, capture_read_guest,
                                  const_cast<Capture*>(&cap), flatbuf.data(), flatbuf.size())) {
        throw std::runtime_error("pre-snapshot image flatbuf unresolved");
    }
    for (size_t im = 0; im < cs.images.size(); ++im) {
        const auto& binding = cs.images[im];
        uint32_t tsharp[8]{};
        gcn_image_desc desc{};
        if (!gcn_shader_fetch_image_sharp(cs.handle, uint32_t(im), flatbuf.data(), tsharp))
            throw std::runtime_error("pre-snapshot image sharp unresolved");
        gcn_decode_image(tsharp, &desc);
        const uint32_t w = std::clamp(desc.width, 1u, 16384u);
        const uint32_t h = std::clamp(desc.height, 1u, 16384u);
        const VkFormat fmt = binding.is_integer ? VK_FORMAT_R32G32B32A32_UINT : VK_FORMAT_R32G32B32A32_SFLOAT;
        const auto key = std::make_tuple(desc.base_address, w, h, static_cast<int>(fmt));
        if (res.shared_images.find(key) == res.shared_images.end()) {
            VkImageResource img = make_image(device, physical, w, h, fmt,
                                             VK_IMAGE_USAGE_SAMPLED_BIT | VK_IMAGE_USAGE_STORAGE_BIT |
                                                 VK_IMAGE_USAGE_TRANSFER_SRC_BIT | VK_IMAGE_USAGE_TRANSFER_DST_BIT);
            res.shared_images[key] = img;
            res.images.push_back(img);
            e3_initialize_image(device, physical, command, cap, desc, img, res);
        }
    }
}

// Dump exact pre-dispatch input snapshot (all shared buffer unions + all shared images) to `dir`.
void e3_dump_input_snapshot(VkContext& ctx, const std::filesystem::path& dir, unsigned target_d,
                            const DispatchSnapshot& snap, const ComputePassResources& res) {
    std::filesystem::create_directories(dir);
    std::ostringstream js;
    js << "{\n";
    js << "  \"dispatch\": \"" << dispatch_tag_2d(target_d) << "\",\n";
    js << "  \"code_addr\": \"0x" << std::hex << snap.code_addr << std::dec << "\",\n";
    js << "  \"dims\": [" << snap.dims[0] << ", " << snap.dims[1] << ", " << snap.dims[2] << "],\n";
    js << "  \"user_data\": [";
    for (int i = 0; i < 16; ++i) js << (i ? ", " : "") << snap.user_data[i];
    js << "],\n";

    js << "  \"buffers\": [\n";
    size_t bi = 0;
    for (const auto& [base, entry] : res.shared_buffers) {
        auto it = e3_mapped.find(entry.first.buffer);
        if (it == e3_mapped.end()) throw std::runtime_error("snapshot dump: unmapped shared buffer");
        const std::string fname = "union-" + std::to_string(base) + ".bin";
        e3_write((dir / fname).string(), it->second, entry.second);
        const std::string digest = e3_fips_sha256_hex(it->second, entry.second);
        js << "    {\"base\": " << base << ", \"bytes\": " << entry.second
           << ", \"file\": \"" << fname << "\", \"sha256\": \"" << digest << "\"}"
           << (++bi < res.shared_buffers.size() ? "," : "") << "\n";
    }
    js << "  ],\n";

    js << "  \"images\": [\n";
    size_t ii = 0;
    for (const auto& [key, img] : res.shared_images) {
        const auto [base, w, h, fmt_int] = key;
        const VkFormat fmt = static_cast<VkFormat>(fmt_int);
        const bool is_int = (fmt == VK_FORMAT_R32G32B32A32_UINT);
        CsStorageOutput view_desc{img, w, h, fmt, is_int};
        const auto pixels = read_compute_uint_image(ctx.device, ctx.physical, ctx.queue, ctx.command_pool, view_desc);
        const size_t nbytes = pixels.size() * sizeof(uint32_t);
        const std::string fname = "image-" + std::to_string(base) + "-" + std::to_string(w) + "x" +
                                  std::to_string(h) + "-" + std::to_string(fmt_int) + ".bin";
        e3_write((dir / fname).string(), pixels.data(), nbytes);
        const std::string digest = e3_fips_sha256_hex(pixels.data(), nbytes);
        js << "    {\"base\": " << base << ", \"width\": " << w << ", \"height\": " << h
           << ", \"vk_format\": " << fmt_int << ", \"bytes\": " << nbytes
           << ", \"file\": \"" << fname << "\", \"sha256\": \"" << digest << "\"}"
           << (++ii < res.shared_images.size() ? "," : "") << "\n";
    }
    js << "  ]\n";
    js << "}\n";
    e3_write((dir / "snapshot.json").string(), js.str().data(), js.str().size());
    std::cout << "E3_SNAPSHOT_DUMPED dir=" << dir.string() << " dispatch=" << dispatch_tag_2d(target_d)
              << " buffers=" << res.shared_buffers.size() << " images=" << res.shared_images.size() << "\n";
}

// Load pre-dispatch input snapshot from `dir` into `res.shared_buffers` and `res.shared_images`
// (verifying dispatch tag, code_addr, and SHA-256 of every buffer/image blob).
void e3_load_input_snapshot(VkContext& ctx, VkCommandBuffer command, const std::filesystem::path& dir,
                            unsigned expected_d, const DispatchSnapshot& snap, ComputePassResources& res) {
    const auto root = f952::parse_json(e3_read_text(dir / "snapshot.json"));
    if (!root.is_object()) throw std::runtime_error("snapshot.json root must be object");
    const auto* jd = root.find("dispatch");
    if (!jd || jd->as_string("dispatch") != dispatch_tag_2d(expected_d)) {
        throw std::runtime_error("snapshot dispatch mismatch (expected " + dispatch_tag_2d(expected_d) + ")");
    }
    if (const auto* jca = root.find("code_addr")) {
        if (jca->as_u64("code_addr") != snap.code_addr) {
            throw std::runtime_error("snapshot code_addr mismatch with PM4");
        }
    }
    const auto* jbufs = root.find("buffers");
    const auto* jimgs = root.find("images");
    if (!jbufs || !jbufs->is_array() || !jimgs || !jimgs->is_array()) {
        throw std::runtime_error("snapshot.json missing buffers/images arrays");
    }

    for (const auto& jb : jbufs->as_array("buffers")) {
        const uint64_t base = jb.find("base")->as_u64("buffer.base");
        const uint64_t bytes = jb.find("bytes")->as_u64("buffer.bytes");
        const std::string fname = jb.find("file")->as_string("buffer.file");
        const std::string expect_sha = jb.find("sha256")->as_string("buffer.sha256");
        const auto raw = e3_read_bytes(dir / fname);
        if (raw.size() != bytes) throw std::runtime_error("snapshot buffer size mismatch: " + fname);
        const std::string got_sha = e3_fips_sha256_hex(raw.data(), raw.size());
        if (got_sha != expect_sha) throw std::runtime_error("snapshot buffer SHA-256 mismatch: " + fname);
        auto buf = make_uploaded_buffer(ctx.device, ctx.physical, raw.data(), raw.size(),
                                        VK_BUFFER_USAGE_STORAGE_BUFFER_BIT);
        res.buffers.push_back(buf);
        res.shared_buffers[base] = {buf, raw.size()};
    }

    for (const auto& ji : jimgs->as_array("images")) {
        const uint64_t base = ji.find("base")->as_u64("image.base");
        const uint32_t w = ji.find("width")->as_u32("image.width");
        const uint32_t h = ji.find("height")->as_u32("image.height");
        const int fmt_int = static_cast<int>(ji.find("vk_format")->as_u32("image.vk_format"));
        const uint64_t bytes = ji.find("bytes")->as_u64("image.bytes");
        const std::string fname = ji.find("file")->as_string("image.file");
        const std::string expect_sha = ji.find("sha256")->as_string("image.sha256");
        const auto raw = e3_read_bytes(dir / fname);
        if (raw.size() != bytes) throw std::runtime_error("snapshot image size mismatch: " + fname);
        const std::string got_sha = e3_fips_sha256_hex(raw.data(), raw.size());
        if (got_sha != expect_sha) throw std::runtime_error("snapshot image SHA-256 mismatch: " + fname);
        const VkFormat fmt = static_cast<VkFormat>(fmt_int);
        VkImageResource img = make_image(ctx.device, ctx.physical, w, h, fmt,
                                         VK_IMAGE_USAGE_SAMPLED_BIT | VK_IMAGE_USAGE_STORAGE_BIT |
                                             VK_IMAGE_USAGE_TRANSFER_SRC_BIT | VK_IMAGE_USAGE_TRANSFER_DST_BIT);
        res.shared_images[std::make_tuple(base, w, h, fmt_int)] = img;
        res.images.push_back(img);
        e3_upload_raw_image_snapshot(ctx.device, ctx.physical, command, img, w, h, raw, res);
    }

    std::cout << "E3_SNAPSHOT_LOADED dir=" << dir.string() << " dispatch=" << dispatch_tag_2d(expected_d)
              << " buffers=" << res.shared_buffers.size() << " images=" << res.shared_images.size() << "\n";
}

// Record a single dispatch `d` (either oracle or external f952) into `command`.
void e3_record_single_dispatch(VkDevice device, VkPhysicalDevice physical, VkCommandBuffer command,
                               uint32_t d, const ComputeShader& cs, const DispatchSnapshot& snap,
                               const Capture& cap, ComputePassResources& res,
                               bool use_external,
                               const std::vector<uint32_t>* ext_spv,
                               const f952::F952Metadata* ext_meta,
                               const f952::SpirvModuleInspection* ext_spv_info,
                               std::vector<f952::MatchedBinding>* out_ext_matches) {
    VkPhysicalDeviceProperties push_props{};
    vkGetPhysicalDeviceProperties(physical, &push_props);
    const uint32_t oracle_push_size =
        std::min<uint32_t>(static_cast<uint32_t>(sizeof(gcn_push_data)),
                           push_props.limits.maxPushConstantsSize);

    std::vector<uint32_t> flatbuf(std::max<size_t>(cs.info.flatbuf_size_dw, 16), 0);
    if (!gcn_shader_build_flatbuf(cs.handle, snap.user_data, capture_read_guest,
                                  const_cast<Capture*>(&cap), flatbuf.data(), flatbuf.size())) {
        throw std::runtime_error("dispatch flatbuf unresolved");
    }

    if (!use_external) {
        std::vector<VkDescriptorSetLayoutBinding> dslb;
        for (const auto& b : cs.buffers)
            dslb.push_back({b.spirv_binding, VK_DESCRIPTOR_TYPE_STORAGE_BUFFER, 1, VK_SHADER_STAGE_COMPUTE_BIT, nullptr});
        for (const auto& im : cs.images)
            dslb.push_back({im.spirv_binding, im.is_storage ? VK_DESCRIPTOR_TYPE_STORAGE_IMAGE : VK_DESCRIPTOR_TYPE_SAMPLED_IMAGE, 1, VK_SHADER_STAGE_COMPUTE_BIT, nullptr});
        for (const auto& sm : cs.samplers)
            dslb.push_back({sm.spirv_binding, VK_DESCRIPTOR_TYPE_SAMPLER, 1, VK_SHADER_STAGE_COMPUTE_BIT, nullptr});

        VkDescriptorSetLayoutCreateInfo li{VK_STRUCTURE_TYPE_DESCRIPTOR_SET_LAYOUT_CREATE_INFO};
        li.bindingCount = static_cast<uint32_t>(dslb.size());
        li.pBindings = dslb.empty() ? nullptr : dslb.data();
        VkDescriptorSetLayout dsl = VK_NULL_HANDLE;
        vk_check(vkCreateDescriptorSetLayout(device, &li, nullptr, &dsl), "vkCreateDescriptorSetLayout(oracle)");
        res.set_layouts.push_back(dsl);

        VkPushConstantRange pcr{VK_SHADER_STAGE_COMPUTE_BIT, 0, oracle_push_size};
        VkPipelineLayoutCreateInfo pli{VK_STRUCTURE_TYPE_PIPELINE_LAYOUT_CREATE_INFO};
        pli.setLayoutCount = 1;
        pli.pSetLayouts = &dsl;
        pli.pushConstantRangeCount = 1;
        pli.pPushConstantRanges = &pcr;
        VkPipelineLayout pl = VK_NULL_HANDLE;
        vk_check(vkCreatePipelineLayout(device, &pli, nullptr, &pl), "vkCreatePipelineLayout(oracle)");
        res.pipeline_layouts.push_back(pl);

        const std::vector<uint32_t> fitted = fit_push_block(cs.spirv, oracle_push_size);
        VkShaderModuleCreateInfo smi{VK_STRUCTURE_TYPE_SHADER_MODULE_CREATE_INFO};
        smi.codeSize = fitted.size() * sizeof(uint32_t);
        smi.pCode = fitted.data();
        VkShaderModule smod = VK_NULL_HANDLE;
        vk_check(vkCreateShaderModule(device, &smi, nullptr, &smod), "vkCreateShaderModule(oracle)");
        res.modules.push_back(smod);

        VkComputePipelineCreateInfo cpi{VK_STRUCTURE_TYPE_COMPUTE_PIPELINE_CREATE_INFO};
        cpi.stage.sType = VK_STRUCTURE_TYPE_PIPELINE_SHADER_STAGE_CREATE_INFO;
        cpi.stage.stage = VK_SHADER_STAGE_COMPUTE_BIT;
        cpi.stage.module = smod;
        cpi.stage.pName = "main";
        cpi.layout = pl;
        VkPipeline pipe = VK_NULL_HANDLE;
        vk_check(vkCreateComputePipelines(device, VK_NULL_HANDLE, 1, &cpi, nullptr, &pipe), "vkCreateComputePipelines(oracle)");
        res.pipelines.push_back(pipe);

        gcn_push_data push{};
        std::vector<VkWriteDescriptorSet> writes;
        std::vector<VkDescriptorBufferInfo> buffer_infos;
        std::vector<VkDescriptorImageInfo> image_infos;
        writes.reserve(cs.buffers.size() + cs.images.size() + cs.samplers.size());
        buffer_infos.reserve(cs.buffers.size());
        image_infos.reserve(cs.images.size() + cs.samplers.size());

        for (size_t b = 0; b < cs.buffers.size(); ++b) {
            const auto& binding = cs.buffers[b];
            uint32_t vsharp[4]{};
            gcn_buffer_desc desc{};
            const bool fetched = gcn_shader_fetch_buffer_sharp(cs.handle, uint32_t(b), flatbuf.data(), cs.code_addr, vsharp);
            if (fetched) gcn_decode_buffer(vsharp, &desc);
            VkBufferResource buf{};
            VkDeviceSize bound_size = 0, descriptor_offset = 0, residual = 0;
            if (binding.type == GCN_BUFFER_FLATBUF) {
                bound_size = flatbuf.size() * sizeof(uint32_t);
                buf = make_uploaded_buffer(device, physical, flatbuf.data(), bound_size, VK_BUFFER_USAGE_STORAGE_BUFFER_BIT);
                res.buffers.push_back(buf);
            } else if (binding.type == GCN_BUFFER_GUEST) {
                if (!fetched || !desc.valid || !desc.base_address || !desc.size_bytes)
                    throw std::runtime_error("dispatch buffer unresolved");
                auto sb = res.shared_buffers.upper_bound(desc.base_address);
                if (sb == res.shared_buffers.begin()) throw std::runtime_error("guest buffer outside unions");
                --sb;
                const uint64_t logical_offset = desc.base_address - sb->first;
                const uint64_t align = push_props.limits.minStorageBufferOffsetAlignment;
                descriptor_offset = logical_offset & ~(align - 1);
                residual = logical_offset - descriptor_offset;
                buf = sb->second.first;
                bound_size = desc.size_bytes;
                push.buf_offsets[binding.buffer_slot] = uint8_t(residual);
            } else {
                throw std::runtime_error("unsupported dispatch buffer kind");
            }
            push.buf_sizes[binding.buffer_slot] = uint32_t(bound_size);
            buffer_infos.push_back({buf.buffer, descriptor_offset, bound_size + residual});
            writes.push_back({VK_STRUCTURE_TYPE_WRITE_DESCRIPTOR_SET, nullptr, VK_NULL_HANDLE,
                              binding.spirv_binding, 0, 1, VK_DESCRIPTOR_TYPE_STORAGE_BUFFER,
                              nullptr, &buffer_infos.back(), nullptr});
        }
        for (size_t im = 0; im < cs.images.size(); ++im) {
            const auto& binding = cs.images[im];
            uint32_t tsharp[8]{};
            gcn_image_desc desc{};
            if (!gcn_shader_fetch_image_sharp(cs.handle, uint32_t(im), flatbuf.data(), tsharp))
                throw std::runtime_error("compute image descriptor unresolved");
            gcn_decode_image(tsharp, &desc);
            const uint32_t w = std::clamp(desc.width, 1u, 16384u);
            const uint32_t h = std::clamp(desc.height, 1u, 16384u);
            const VkFormat fmt = binding.is_integer ? VK_FORMAT_R32G32B32A32_UINT : VK_FORMAT_R32G32B32A32_SFLOAT;
            const auto key = std::make_tuple(desc.base_address, w, h, static_cast<int>(fmt));
            auto si = res.shared_images.find(key);
            VkImageResource img{};
            if (si == res.shared_images.end()) {
                img = make_image(device, physical, w, h, fmt,
                                 VK_IMAGE_USAGE_SAMPLED_BIT | VK_IMAGE_USAGE_STORAGE_BIT |
                                     VK_IMAGE_USAGE_TRANSFER_SRC_BIT | VK_IMAGE_USAGE_TRANSFER_DST_BIT);
                res.shared_images[key] = img;
                res.images.push_back(img);
                e3_initialize_image(device, physical, command, cap, desc, img, res);
            } else {
                img = si->second;
            }
            if (binding.is_storage) res.storage_outputs[desc.base_address] = {img, w, h, fmt, binding.is_integer};
            image_infos.push_back({VK_NULL_HANDLE, img.view, VK_IMAGE_LAYOUT_GENERAL});
            writes.push_back({VK_STRUCTURE_TYPE_WRITE_DESCRIPTOR_SET, nullptr, VK_NULL_HANDLE,
                              binding.spirv_binding, 0, 1,
                              binding.is_storage ? VK_DESCRIPTOR_TYPE_STORAGE_IMAGE : VK_DESCRIPTOR_TYPE_SAMPLED_IMAGE,
                              &image_infos.back(), nullptr, nullptr});
        }
        for (size_t sm = 0; sm < cs.samplers.size(); ++sm) {
            const auto& binding = cs.samplers[sm];
            VkSamplerCreateInfo sci{VK_STRUCTURE_TYPE_SAMPLER_CREATE_INFO};
            sci.magFilter = VK_FILTER_NEAREST;
            sci.minFilter = VK_FILTER_NEAREST;
            sci.mipmapMode = VK_SAMPLER_MIPMAP_MODE_NEAREST;
            sci.addressModeU = VK_SAMPLER_ADDRESS_MODE_CLAMP_TO_EDGE;
            sci.addressModeV = VK_SAMPLER_ADDRESS_MODE_CLAMP_TO_EDGE;
            sci.addressModeW = VK_SAMPLER_ADDRESS_MODE_CLAMP_TO_EDGE;
            VkSampler sampler = VK_NULL_HANDLE;
            vk_check(vkCreateSampler(device, &sci, nullptr, &sampler), "vkCreateSampler(oracle)");
            res.samplers.push_back(sampler);
            image_infos.push_back({sampler, VK_NULL_HANDLE, VK_IMAGE_LAYOUT_UNDEFINED});
            writes.push_back({VK_STRUCTURE_TYPE_WRITE_DESCRIPTOR_SET, nullptr, VK_NULL_HANDLE,
                              binding.spirv_binding, 0, 1, VK_DESCRIPTOR_TYPE_SAMPLER,
                              &image_infos.back(), nullptr, nullptr});
        }

        VkDescriptorSetAllocateInfo dsai{VK_STRUCTURE_TYPE_DESCRIPTOR_SET_ALLOCATE_INFO};
        dsai.descriptorPool = res.pool;
        dsai.descriptorSetCount = 1;
        dsai.pSetLayouts = &dsl;
        VkDescriptorSet set = VK_NULL_HANDLE;
        vk_check(vkAllocateDescriptorSets(device, &dsai, &set), "vkAllocateDescriptorSets(oracle)");
        for (auto& w : writes) w.dstSet = set;
        if (!writes.empty()) vkUpdateDescriptorSets(device, uint32_t(writes.size()), writes.data(), 0, nullptr);
        vkCmdBindPipeline(command, VK_PIPELINE_BIND_POINT_COMPUTE, pipe);
        vkCmdBindDescriptorSets(command, VK_PIPELINE_BIND_POINT_COMPUTE, pl, 0, 1, &set, 0, nullptr);
        vkCmdPushConstants(command, pl, VK_SHADER_STAGE_COMPUTE_BIT, 0, oracle_push_size, &push);
        vkCmdDispatch(command, snap.dims[0], snap.dims[1], snap.dims[2]);
    } else {
        if (!ext_spv || !ext_meta || !ext_spv_info) {
            throw std::runtime_error("f952 external module state missing");
        }
        if (ext_meta->code_addr && *ext_meta->code_addr != snap.code_addr) {
            throw std::runtime_error("f952 runtime_info.code_addr mismatch with PM4 snapshot");
        }
        if (ext_meta->subgroup_size && *ext_meta->subgroup_size != e3_subgroup) {
            throw std::runtime_error("f952 runtime_info.subgroup_size mismatch with device");
        }
        if (ext_meta->expected_user_data) {
            for (size_t u = 0; u < f952::kNumUserDataRegs; ++u) {
                if ((*ext_meta->expected_user_data)[u] != snap.user_data[u]) {
                    throw std::runtime_error("f952 runtime_info.user_data mismatch at reg " + std::to_string(u));
                }
            }
        }

        f952::BankResourceCatalog catalog;
        catalog.flatbuf_words = flatbuf;
        const uint64_t align = push_props.limits.minStorageBufferOffsetAlignment;

        for (size_t b = 0; b < cs.buffers.size(); ++b) {
            const auto& bb = cs.buffers[b];
            if (bb.type != GCN_BUFFER_GUEST) continue;
            uint32_t vsharp[4]{};
            gcn_buffer_desc desc{};
            if (!gcn_shader_fetch_buffer_sharp(cs.handle, uint32_t(b), flatbuf.data(), cs.code_addr, vsharp))
                throw std::runtime_error("f952 catalog buffer sharp unresolved");
            gcn_decode_buffer(vsharp, &desc);
            auto sb = res.shared_buffers.upper_bound(desc.base_address);
            if (sb == res.shared_buffers.begin()) throw std::runtime_error("f952 catalog buffer outside unions");
            --sb;
            const uint64_t logical_offset = desc.base_address - sb->first;
            if (logical_offset > sb->second.second || desc.size_bytes > sb->second.second - logical_offset)
                throw std::runtime_error("f952 catalog logical buffer outside union");
            const uint64_t descriptor_offset = logical_offset & ~(align - 1);
            const uint32_t residual = static_cast<uint32_t>(logical_offset - descriptor_offset);

            f952::BankBufferEntry entry{};
            entry.guest_va = desc.base_address;
            entry.size_bytes = desc.size_bytes;
            entry.access = bb.is_written ? f952::AccessMode::ReadWrite : f952::AccessMode::Read;
            entry.format = "RAW";
            entry.union_base = sb->first;
            entry.descriptor_offset = descriptor_offset;
            entry.residual = residual;
            entry.vk_buffer = sb->second.first.buffer;
            catalog.buffers.push_back(entry);
        }

        for (size_t im = 0; im < cs.images.size(); ++im) {
            const auto& ib = cs.images[im];
            uint32_t tsharp[8]{};
            gcn_image_desc desc{};
            if (!gcn_shader_fetch_image_sharp(cs.handle, uint32_t(im), flatbuf.data(), tsharp))
                throw std::runtime_error("f952 catalog image sharp unresolved");
            gcn_decode_image(tsharp, &desc);
            const uint32_t w = std::clamp(desc.width, 1u, 16384u);
            const uint32_t h = std::clamp(desc.height, 1u, 16384u);
            VkFormat fmt = ib.is_integer ? VK_FORMAT_R32G32B32A32_UINT : VK_FORMAT_R32G32B32A32_SFLOAT;
            if (e3_native_r8_views && ib.is_integer) {
                if (desc.data_format == 1 && desc.num_format == 4) fmt = VK_FORMAT_R8_UINT;
                else if (desc.data_format == 3 && desc.num_format == 4) fmt = VK_FORMAT_R8G8_UINT;
                else throw std::runtime_error("native-r8-views unsupported image format");
            }
            const auto key = std::make_tuple(desc.base_address, w, h, static_cast<int>(fmt));
            auto si = res.shared_images.find(key);
            VkImageResource img{};
            if (si == res.shared_images.end()) {
                img = make_image(device, physical, w, h, fmt,
                                 VK_IMAGE_USAGE_SAMPLED_BIT | VK_IMAGE_USAGE_STORAGE_BIT |
                                     VK_IMAGE_USAGE_TRANSFER_SRC_BIT | VK_IMAGE_USAGE_TRANSFER_DST_BIT);
                res.shared_images[key] = img;
                res.images.push_back(img);
                if (e3_native_r8_views && (fmt == VK_FORMAT_R8_UINT || fmt == VK_FORMAT_R8G8_UINT)) {
                    e3_initialize_image_native(device, physical, command, cap, desc, img, res);
                } else {
                    e3_initialize_image(device, physical, command, cap, desc, img, res);
                }
            } else {
                img = si->second;
            }
            if (ib.is_storage) res.storage_outputs[desc.base_address] = {img, w, h, fmt, ib.is_integer};

            const uint32_t channels = desc.data_format == 1 ? 1u : (desc.data_format == 3 ? 2u : 4u);
            const uint64_t padded_h = (desc.tiling_index == 13) ? ((desc.height + 7ull) & ~7ull) : desc.height;
            f952::BankImageEntry entry{};
            entry.guest_va = desc.base_address;
            entry.size_bytes = uint64_t(desc.pitch) * padded_h * channels;
            entry.logical_bytes = uint64_t(desc.width) * desc.height * channels;
            entry.access = ib.is_storage ? f952::AccessMode::ReadWrite : f952::AccessMode::Read;
            entry.format = f952::canonical_image_format_from_gcn(desc.data_format, desc.num_format);
            entry.width = desc.width;
            entry.height = desc.height;
            entry.pitch = desc.pitch;
            entry.data_format = desc.data_format;
            entry.num_format = desc.num_format;
            entry.tiling_index = desc.tiling_index;
            entry.vk_image = img.image;
            entry.vk_view = img.view;
            entry.vk_format = fmt;
            catalog.images.push_back(entry);
        }

        for (size_t sm = 0; sm < cs.samplers.size(); ++sm) {
            VkSamplerCreateInfo sci{VK_STRUCTURE_TYPE_SAMPLER_CREATE_INFO};
            sci.magFilter = VK_FILTER_NEAREST;
            sci.minFilter = VK_FILTER_NEAREST;
            sci.mipmapMode = VK_SAMPLER_MIPMAP_MODE_NEAREST;
            sci.addressModeU = VK_SAMPLER_ADDRESS_MODE_CLAMP_TO_EDGE;
            sci.addressModeV = VK_SAMPLER_ADDRESS_MODE_CLAMP_TO_EDGE;
            sci.addressModeW = VK_SAMPLER_ADDRESS_MODE_CLAMP_TO_EDGE;
            VkSampler sampler = VK_NULL_HANDLE;
            vk_check(vkCreateSampler(device, &sci, nullptr, &sampler), "vkCreateSampler(f952)");
            res.samplers.push_back(sampler);
            catalog.samplers.push_back({f952::AccessMode::Read, "SAMPLER", sampler});
        }

        const auto matched = f952::match_f952_bindings(*ext_meta, *ext_spv_info, catalog);
        if (out_ext_matches) *out_ext_matches = matched;

        std::vector<VkDescriptorSetLayoutBinding> dslb;
        for (const auto& [b_id, b_decl] : ext_spv_info->set0_bindings) {
            dslb.push_back({b_id, b_decl.descriptor_type, 1, VK_SHADER_STAGE_COMPUTE_BIT, nullptr});
        }
        VkDescriptorSetLayoutCreateInfo li{VK_STRUCTURE_TYPE_DESCRIPTOR_SET_LAYOUT_CREATE_INFO};
        li.bindingCount = static_cast<uint32_t>(dslb.size());
        li.pBindings = dslb.empty() ? nullptr : dslb.data();
        VkDescriptorSetLayout dsl = VK_NULL_HANDLE;
        vk_check(vkCreateDescriptorSetLayout(device, &li, nullptr, &dsl), "vkCreateDescriptorSetLayout(f952)");
        res.set_layouts.push_back(dsl);

        VkPushConstantRange pcr{VK_SHADER_STAGE_COMPUTE_BIT, 0, ext_meta->push_data_size};
        VkPipelineLayoutCreateInfo pli{VK_STRUCTURE_TYPE_PIPELINE_LAYOUT_CREATE_INFO};
        pli.setLayoutCount = 1;
        pli.pSetLayouts = &dsl;
        pli.pushConstantRangeCount = 1;
        pli.pPushConstantRanges = &pcr;
        VkPipelineLayout pl = VK_NULL_HANDLE;
        vk_check(vkCreatePipelineLayout(device, &pli, nullptr, &pl), "vkCreatePipelineLayout(f952)");
        res.pipeline_layouts.push_back(pl);

        VkShaderModuleCreateInfo smi{VK_STRUCTURE_TYPE_SHADER_MODULE_CREATE_INFO};
        smi.codeSize = ext_spv->size() * sizeof(uint32_t);
        smi.pCode = ext_spv->data();
        VkShaderModule smod = VK_NULL_HANDLE;
        vk_check(vkCreateShaderModule(device, &smi, nullptr, &smod), "vkCreateShaderModule(f952)");
        res.modules.push_back(smod);

        VkComputePipelineCreateInfo cpi{VK_STRUCTURE_TYPE_COMPUTE_PIPELINE_CREATE_INFO};
        cpi.stage.sType = VK_STRUCTURE_TYPE_PIPELINE_SHADER_STAGE_CREATE_INFO;
        cpi.stage.stage = VK_SHADER_STAGE_COMPUTE_BIT;
        cpi.stage.module = smod;
        cpi.stage.pName = "main";
        cpi.layout = pl;
        VkPipeline pipe = VK_NULL_HANDLE;
        vk_check(vkCreateComputePipelines(device, VK_NULL_HANDLE, 1, &cpi, nullptr, &pipe), "vkCreateComputePipelines(f952)");
        res.pipelines.push_back(pipe);

        std::vector<std::pair<uint32_t, uint32_t>> buf_slot_residuals;
        std::vector<VkWriteDescriptorSet> writes;
        std::vector<VkDescriptorBufferInfo> buffer_infos;
        std::vector<VkDescriptorImageInfo> image_infos;
        writes.reserve(matched.size());
        buffer_infos.reserve(matched.size());
        image_infos.reserve(matched.size());

        for (const auto& m : matched) {
            if (m.is_flatbuf) {
                const VkDeviceSize fb_bytes = flatbuf.size() * sizeof(uint32_t);
                auto fb_buf = make_uploaded_buffer(device, physical, flatbuf.data(), fb_bytes,
                                                   VK_BUFFER_USAGE_STORAGE_BUFFER_BIT);
                res.buffers.push_back(fb_buf);
                if (m.spec.buffer_slot) buf_slot_residuals.push_back({*m.spec.buffer_slot, 0u});
                buffer_infos.push_back({fb_buf.buffer, 0, fb_bytes});
                writes.push_back({VK_STRUCTURE_TYPE_WRITE_DESCRIPTOR_SET, nullptr, VK_NULL_HANDLE,
                                  m.spec.spirv_binding, 0, 1, VK_DESCRIPTOR_TYPE_STORAGE_BUFFER,
                                  nullptr, &buffer_infos.back(), nullptr});
            } else if (m.buffer) {
                if (m.spec.buffer_slot) buf_slot_residuals.push_back({*m.spec.buffer_slot, m.buffer->residual});
                buffer_infos.push_back({m.buffer->vk_buffer, m.buffer->descriptor_offset,
                                        m.buffer->size_bytes + m.buffer->residual});
                writes.push_back({VK_STRUCTURE_TYPE_WRITE_DESCRIPTOR_SET, nullptr, VK_NULL_HANDLE,
                                  m.spec.spirv_binding, 0, 1, VK_DESCRIPTOR_TYPE_STORAGE_BUFFER,
                                  nullptr, &buffer_infos.back(), nullptr});
                std::cout << "E3_F952_BIND_BUFFER dispatch=" << d << " spv_binding=" << m.spec.spirv_binding
                          << " guest=" << m.buffer->guest_va << " bytes=" << m.buffer->size_bytes
                          << " access=" << f952::access_mode_name(m.spec.access)
                          << " offset=" << m.buffer->descriptor_offset << " residual=" << m.buffer->residual << "\n";
            } else if (m.image) {
                if (!e3_native_r8_views && m.image_decision->strategy != f952::ImageViewStrategy::WidenedRgba32Uint) {
                    throw std::runtime_error("f952 native non-widened view requested for binding " +
                                             std::to_string(m.spec.spirv_binding) + ": " +
                                             m.image_decision->justification +
                                             " (requires --native-r8-views)");
                }
                if (m.image->vk_format != m.image_decision->vk_format) {
                    throw std::runtime_error("f952 image backing VkFormat mismatch at binding " +
                                             std::to_string(m.spec.spirv_binding));
                }
                const char* view_name = (m.image->vk_format == VK_FORMAT_R8_UINT) ? "R8_UINT"
                                      : (m.image->vk_format == VK_FORMAT_R8G8_UINT ? "R8G8_UINT" : "RGBA32_UINT");
                std::cout << "E3_F952_BIND_IMAGE dispatch=" << d << " spv_binding=" << m.spec.spirv_binding
                          << " guest=" << m.image->guest_va << " format=" << m.image->format
                          << " view=" << view_name << " justification=\"" << m.image_decision->justification << "\"\n";
                image_infos.push_back({VK_NULL_HANDLE, m.image->vk_view, VK_IMAGE_LAYOUT_GENERAL});
                writes.push_back({VK_STRUCTURE_TYPE_WRITE_DESCRIPTOR_SET, nullptr, VK_NULL_HANDLE,
                                  m.spec.spirv_binding, 0, 1,
                                  m.spec.kind == f952::ResourceKind::StorageImage
                                      ? VK_DESCRIPTOR_TYPE_STORAGE_IMAGE
                                      : VK_DESCRIPTOR_TYPE_SAMPLED_IMAGE,
                                  &image_infos.back(), nullptr, nullptr});
            } else if (m.sampler) {
                image_infos.push_back({m.sampler->vk_sampler, VK_NULL_HANDLE, VK_IMAGE_LAYOUT_UNDEFINED});
                writes.push_back({VK_STRUCTURE_TYPE_WRITE_DESCRIPTOR_SET, nullptr, VK_NULL_HANDLE,
                                  m.spec.spirv_binding, 0, 1, VK_DESCRIPTOR_TYPE_SAMPLER,
                                  &image_infos.back(), nullptr, nullptr});
            }
        }

        std::array<uint32_t, f952::kNumUserDataRegs> ud{};
        std::memcpy(ud.data(), snap.user_data, sizeof(ud));
        const f952::PushData f952_push =
            f952::build_f952_push_data(ud, ext_meta->ud_mask, buf_slot_residuals);

        VkDescriptorSetAllocateInfo dsai{VK_STRUCTURE_TYPE_DESCRIPTOR_SET_ALLOCATE_INFO};
        dsai.descriptorPool = res.pool;
        dsai.descriptorSetCount = 1;
        dsai.pSetLayouts = &dsl;
        VkDescriptorSet set = VK_NULL_HANDLE;
        vk_check(vkAllocateDescriptorSets(device, &dsai, &set), "vkAllocateDescriptorSets(f952)");
        for (auto& w : writes) w.dstSet = set;
        if (!writes.empty()) vkUpdateDescriptorSets(device, uint32_t(writes.size()), writes.data(), 0, nullptr);
        vkCmdBindPipeline(command, VK_PIPELINE_BIND_POINT_COMPUTE, pipe);
        vkCmdBindDescriptorSets(command, VK_PIPELINE_BIND_POINT_COMPUTE, pl, 0, 1, &set, 0, nullptr);
        vkCmdPushConstants(command, pl, VK_SHADER_STAGE_COMPUTE_BIT, 0, ext_meta->push_data_size, &f952_push);
        vkCmdDispatch(command, snap.dims[0], snap.dims[1], snap.dims[2]);
        std::cout << "E3_F952_DISPATCH dispatch=" << d << " push_bytes=" << ext_meta->push_data_size
                  << " ud_mask=0x" << std::hex << ext_meta->ud_mask << std::dec
                  << " dims=(" << snap.dims[0] << "," << snap.dims[1] << "," << snap.dims[2] << ")\n";
    }

    VkMemoryBarrier mb{VK_STRUCTURE_TYPE_MEMORY_BARRIER};
    mb.srcAccessMask = VK_ACCESS_SHADER_WRITE_BIT;
    mb.dstAccessMask = VK_ACCESS_SHADER_READ_BIT | VK_ACCESS_SHADER_WRITE_BIT;
    vkCmdPipelineBarrier(command, VK_PIPELINE_STAGE_COMPUTE_SHADER_BIT,
                         VK_PIPELINE_STAGE_COMPUTE_SHADER_BIT, 0, 1, &mb, 0, nullptr, 0, nullptr);
}

} // namespace

int main(int argc, char** argv) {
    try {
        std::string capture_path;
        unsigned stop = 0;
        std::string external_dir;
        std::string external_root;
        unsigned external_dispatch = 0;
        std::string dump_snapshot_dir;
        std::string load_snapshot_dir;
        std::string spirv_val = "C:/VulkanSDK/1.4.363.0/Bin/spirv-val.exe";

        for (int i = 1; i < argc; ++i) {
            const std::string arg = argv[i];
            if (arg == "--capture" && i + 1 < argc) {
                capture_path = argv[++i];
            } else if (arg == "--stop-after" && i + 1 < argc) {
                stop = parse_dispatch_tag(argv[++i]);
            } else if (arg == "--external-f952" && i + 1 < argc) {
                external_dir = argv[++i];
            } else if (arg == "--external-f952-root" && i + 1 < argc) {
                external_root = argv[++i];
            } else if (arg == "--external-dispatch" && i + 1 < argc) {
                external_dispatch = parse_dispatch_tag(argv[++i]);
            } else if (arg == "--dump-input-snapshot" && i + 1 < argc) {
                dump_snapshot_dir = argv[++i];
            } else if (arg == "--load-input-snapshot" && i + 1 < argc) {
                load_snapshot_dir = argv[++i];
            } else if (arg == "--native-r8-views") {
                e3_native_r8_views = true;
            } else if (arg == "--spirv-val" && i + 1 < argc) {
                spirv_val = argv[++i];
            } else if (!arg.empty() && arg[0] != '-' && capture_path.empty()) {
                capture_path = arg;
            } else {
                throw std::runtime_error("unknown or incomplete argument: " + arg);
            }
        }
        if (capture_path.empty()) {
            std::cerr << "Usage: bank_f952_d00 <capture.me1cap> [--stop-after d00..d11] "
                         "[--external-f952 <dir> | --external-f952-root <root>] [--external-dispatch d00..d11] "
                         "[--dump-input-snapshot <dir> | --load-input-snapshot <dir>]\n";
            return 2;
        }
        if (!external_dir.empty() && !external_root.empty()) {
            throw std::runtime_error("--external-f952 and --external-f952-root are mutually exclusive");
        }
        if (!dump_snapshot_dir.empty() && !load_snapshot_dir.empty()) {
            throw std::runtime_error("--dump-input-snapshot and --load-input-snapshot are mutually exclusive");
        }
        if (!external_dir.empty() && external_dispatch > stop) {
            throw std::runtime_error("--external-dispatch exceeds --stop-after");
        }
        if (!load_snapshot_dir.empty() && !external_dir.empty() && external_dispatch != stop) {
            throw std::runtime_error("with --load-input-snapshot, --external-dispatch must equal --stop-after");
        }

        e3_stop = stop;
        e3_force_fallback = false;

        Capture cap(capture_path);
        Stats stats;
        ReplayState state;
        state.max_draws = 1;
        state.regs[0xa202] = 0x10;
        for (const auto& s : cap.submits) process_dcb(cap.dwords(s.dcb, s.dcb_bytes), stats, state);
        if (state.dispatches.size() < 12) {
            throw std::runtime_error("capture has fewer than 12 compute dispatches");
        }
        state.dispatches.resize(12);

        VkContext ctx;
        create_vk_context_f952(ctx);
        e3_active_ctx = &ctx;
        VkPhysicalDeviceSubgroupProperties sg{VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_SUBGROUP_PROPERTIES};
        VkPhysicalDeviceProperties2 props{VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_PROPERTIES_2};
        props.pNext = &sg;
        vkGetPhysicalDeviceProperties2(ctx.physical, &props);
        e3_subgroup = sg.subgroupSize;

        if (e3_native_r8_views) {
            VkPhysicalDeviceFeatures2 f2{VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_FEATURES_2};
            vkGetPhysicalDeviceFeatures2(ctx.physical, &f2);
            VkFormatProperties fp8{}, fp88{};
            vkGetPhysicalDeviceFormatProperties(ctx.physical, VK_FORMAT_R8_UINT, &fp8);
            vkGetPhysicalDeviceFormatProperties(ctx.physical, VK_FORMAT_R8G8_UINT, &fp88);
            std::cout << "E3_NATIVE_R8_CAPS readWithoutFormat=" << f2.features.shaderStorageImageReadWithoutFormat
                      << " writeWithoutFormat=" << f2.features.shaderStorageImageWriteWithoutFormat
                      << " R8_UINT_storage=" << ((fp8.optimalTilingFeatures & VK_FORMAT_FEATURE_STORAGE_IMAGE_BIT) ? 1 : 0)
                      << " R8_UINT_sampled=" << ((fp8.optimalTilingFeatures & VK_FORMAT_FEATURE_SAMPLED_IMAGE_BIT) ? 1 : 0)
                      << " R8G8_UINT_storage=" << ((fp88.optimalTilingFeatures & VK_FORMAT_FEATURE_STORAGE_IMAGE_BIT) ? 1 : 0)
                      << " R8G8_UINT_sampled=" << ((fp88.optimalTilingFeatures & VK_FORMAT_FEATURE_SAMPLED_IMAGE_BIT) ? 1 : 0)
                      << "\n";
        }
        std::cout << "E3_DEVICE " << props.properties.deviceName
                  << " vendor=" << props.properties.vendorID
                  << " device=" << props.properties.deviceID
                  << " driver=" << props.properties.driverVersion
                  << " subgroup=" << e3_subgroup
                  << " stop=" << dispatch_tag_2d(stop)
                  << " mode=" << (!external_root.empty() ? "external-f952-chain" : (!external_dir.empty() ? "external-f952" : "oracle"))
                  << " views=" << (e3_native_r8_views ? "native-r8" : "widened-rgba32ui")
                  << " snapshot=" << (!dump_snapshot_dir.empty() ? "dump" : (!load_snapshot_dir.empty() ? "load" : "none"))
                  << " cache=NONE\n";

        // Translate all 12 oracle compute shaders
        std::vector<ComputeShader> cs;
        cs.reserve(12);
        for (unsigned i = 0; i < 12; ++i) {
            auto m = translate_cs(cap, state.dispatches[i], "d" + std::to_string(i), nullptr, false);
            const std::string name = "module-d" + std::to_string(i) + ".spv";
            const auto fitted = fit_push_block(
                m.spirv, std::min<uint32_t>(sizeof(gcn_push_data), props.properties.limits.maxPushConstantsSize));
            e3_write("raw-" + name, m.spirv.data(), m.spirv.size() * 4);
            e3_write(name, fitted.data(), fitted.size() * 4);
            const std::string cmd_str = "\"" + spirv_val + "\" --target-env vulkan1.3 " + name +
                                        " > val-d" + std::to_string(i) + ".log 2>&1";
            const int v = std::system(cmd_str.c_str());
            if (v != 0) {
                std::cerr << "E3_VALIDATION_REJECT d=" << i << " status=" << v << "\n";
                return 12;
            }
            cs.push_back(std::move(m));
        }

        // Optional external f952 package(s) load + validation
        struct ExternalSlot {
            bool active = false;
            std::vector<uint32_t> spv;
            f952::F952Metadata meta;
            f952::SpirvModuleInspection spv_info;
        };
        std::array<ExternalSlot, 12> ext_slots{};
        bool any_external = false;
        auto load_ext_slot = [&](unsigned d_idx, const std::filesystem::path& dir) {
            const std::string tag = dispatch_tag_2d(d_idx);
            const std::filesystem::path spv_path = dir / (tag + "_f952.spv");
            const std::filesystem::path meta_path = dir / (tag + "_metadata.json");
            auto& slot = ext_slots[d_idx];
            slot.spv = e3_read_spirv(spv_path);
            slot.meta = f952::parse_f952_metadata(e3_read_text(meta_path));
            if (e3_native_r8_views) {
                for (auto& b : slot.meta.bindings) {
                    if (b.kind == f952::ResourceKind::SampledImage || b.kind == f952::ResourceKind::StorageImage) {
                        b.prefer_native_view = true;
                    }
                }
            }
            slot.spv_info = f952::inspect_spirv_module(slot.spv);
            const std::string copy_spv = "external-" + tag + "_f952.spv";
            e3_write(copy_spv, slot.spv.data(), slot.spv.size() * 4);
            const std::string cmd_str = "\"" + spirv_val + "\" --target-env vulkan1.3 " + copy_spv +
                                        " > val-external-" + tag + ".log 2>&1";
            const int v = std::system(cmd_str.c_str());
            if (v != 0) {
                std::cerr << "E3_EXTERNAL_VALIDATION_REJECT dispatch=" << tag << " status=" << v << "\n";
                std::exit(13);
            }
            slot.active = true;
            any_external = true;
        };
        if (!external_dir.empty()) {
            load_ext_slot(external_dispatch, std::filesystem::path(external_dir));
        } else if (!external_root.empty()) {
            const unsigned start_d = load_snapshot_dir.empty() ? 0u : stop;
            for (unsigned d_idx = start_d; d_idx <= stop; ++d_idx) {
                load_ext_slot(d_idx, std::filesystem::path(external_root) / dispatch_tag_2d(d_idx));
            }
        }

        ComputePassResources res;
        struct Cleanup {
            VkDevice device;
            ComputePassResources& res;
            std::vector<ComputeShader>& cs;
            ~Cleanup() {
                vkDeviceWaitIdle(device);
                res.destroy(device);
                for (auto& m : cs) {
                    if (m.handle) {
                        gcn_shader_destroy(m.handle);
                        m.handle = nullptr;
                    }
                }
                for (auto& c : g_upload_pool.chunks) {
                    if (c.mapped) vkUnmapMemory(device, c.memory);
                    if (c.memory) vkFreeMemory(device, c.memory, nullptr);
                }
                g_upload_pool.chunks.clear();
                g_upload_pool.device = VK_NULL_HANDLE;
            }
        } cleanup{ctx.device, res, cs};

        std::vector<f952::MatchedBinding> ext_matches;
        auto dispatch_one = [&](VkCommandBuffer cbuf, unsigned d_idx) {
            const auto& slot = ext_slots[d_idx];
            e3_record_single_dispatch(ctx.device, ctx.physical, cbuf, d_idx, cs[d_idx], state.dispatches[d_idx],
                                      cap, res, slot.active,
                                      slot.active ? &slot.spv : nullptr,
                                      slot.active ? &slot.meta : nullptr,
                                      slot.active ? &slot.spv_info : nullptr,
                                      &ext_matches);
        };
        if (dump_snapshot_dir.empty() && load_snapshot_dir.empty() && !any_external) {
            // Default oracle mode: exact unaltered path via record_compute_passes
            VkCommandBuffer cmd = e3_begin_cmd(ctx);
            record_compute_passes(ctx.device, ctx.physical, ctx.queue_family, cmd, cs, state.dispatches, cap, res, nullptr);
            e3_submit_and_wait(ctx, cmd);
        } else if (!load_snapshot_dir.empty()) {
            // Snapshot replay mode: load exact pre-dispatch state and execute ONLY dispatch `stop`
            e3_ensure_descriptor_pool(ctx.device, static_cast<uint32_t>(state.dispatches.size()), res);
            VkCommandBuffer cmd = e3_begin_cmd(ctx);
            e3_load_input_snapshot(ctx, cmd, load_snapshot_dir, stop, state.dispatches[stop], res);
            dispatch_one(cmd, stop);
            e3_submit_and_wait(ctx, cmd);
        } else {
            // Either --dump-input-snapshot or --external-f952 / --external-f952-root
            e3_prescan_12_and_upload_unions(ctx.device, ctx.physical, cs, state.dispatches, cap, res);
            e3_ensure_descriptor_pool(ctx.device, static_cast<uint32_t>(state.dispatches.size()), res);

            if (!dump_snapshot_dir.empty()) {
                VkCommandBuffer pre_cmd = e3_begin_cmd(ctx);
                for (unsigned d = 0; d < stop; ++d) dispatch_one(pre_cmd, d);
                e3_init_dispatch_images_from_capture(ctx.device, ctx.physical, pre_cmd,
                                                     cs[stop], state.dispatches[stop], cap, res);
                e3_submit_and_wait(ctx, pre_cmd);
                e3_dump_input_snapshot(ctx, dump_snapshot_dir, stop, state.dispatches[stop], res);

                VkCommandBuffer target_cmd = e3_begin_cmd(ctx);
                dispatch_one(target_cmd, stop);
                e3_submit_and_wait(ctx, target_cmd);
            } else {
                VkCommandBuffer cmd = e3_begin_cmd(ctx);
                for (unsigned d = 0; d <= stop; ++d) dispatch_one(cmd, d);
                e3_submit_and_wait(ctx, cmd);
            }
        }
        std::cout << "E3_GPU_DONE\n";

        // Readback + SHA-256 of ALL written buffers of `stop` and ALL written planes (including full Y plane)
        std::ofstream meta("resources.tsv");
        meta << "kind\tfile\tbase\tbytes\twidth\theight\tpitch\textent_w\textent_h\tchannels\tdfmt\tnfmt\tstage\tbinding\tsha256\n";

        const auto& last = cs.at(stop);
        std::vector<uint32_t> fb(std::max<size_t>(last.info.flatbuf_size_dw, 16), 0);
        if (!gcn_shader_build_flatbuf(last.handle, state.dispatches.at(stop).user_data,
                                      capture_read_guest, &cap, fb.data(), fb.size())) {
            throw std::runtime_error("flatbuf incomplete");
        }
        for (unsigned b = 0; b < last.buffers.size(); ++b) {
            if (!last.buffers[b].is_written) continue;
            if (last.buffers[b].type != GCN_BUFFER_GUEST) {
                throw std::runtime_error("written non-guest buffer not covered");
            }
            uint32_t sharp[4]{};
            gcn_buffer_desc desc{};
            if (!gcn_shader_fetch_buffer_sharp(last.handle, b, fb.data(), last.code_addr, sharp)) {
                throw std::runtime_error("buffer sharp missing");
            }
            gcn_decode_buffer(sharp, &desc);
            auto it = res.shared_buffers.upper_bound(desc.base_address);
            if (it == res.shared_buffers.begin()) throw std::runtime_error("no containing union");
            --it;
            const uint64_t delta = desc.base_address - it->first;
            if (!desc.valid || delta > it->second.second || desc.size_bytes > it->second.second - delta) {
                throw std::runtime_error("full descriptor buffer not covered");
            }
            auto ptr = e3_mapped.find(it->second.first.buffer);
            if (ptr == e3_mapped.end()) throw std::runtime_error("unmapped buffer");
            const uint8_t* data = ptr->second + delta;
            const std::string digest = e3_fips_sha256_hex(data, desc.size_bytes);
            const std::string name = "buffer-b" + std::to_string(b) + ".bin";
            e3_write(name, data, desc.size_bytes);
            meta << "buffer\t" << name << "\t" << desc.base_address << "\t" << desc.size_bytes
                 << "\t0\t0\t0\t0\t0\t0\t" << unsigned(desc.data_format) << "\t" << unsigned(desc.num_format)
                 << "\t" << stop << "\t" << b << "\t" << digest << "\n";
        }

        std::map<uint64_t, gcn_image_desc> image_meta;
        for (unsigned d = 0; d < cs.size(); ++d) {
            auto& m = cs[d];
            std::vector<uint32_t> flat(std::max<size_t>(m.info.flatbuf_size_dw, 16), 0);
            if (!gcn_shader_build_flatbuf(m.handle, state.dispatches[d].user_data,
                                          capture_read_guest, &cap, flat.data(), flat.size())) {
                throw std::runtime_error("image flatbuf incomplete");
            }
            for (unsigned j = 0; j < m.images.size(); ++j) {
                if (!m.images[j].is_storage) continue;
                uint32_t sharp[8]{};
                gcn_image_desc desc{};
                if (!gcn_shader_fetch_image_sharp(m.handle, j, flat.data(), sharp)) {
                    throw std::runtime_error("image sharp missing");
                }
                gcn_decode_image(sharp, &desc);
                image_meta[desc.base_address] = desc;
            }
        }

        for (auto& kv : res.storage_outputs) {
            const auto& desc = image_meta.at(kv.first);
            const auto& out = kv.second;
            const unsigned channels = desc.data_format == 1 ? 1u : (desc.data_format == 3 ? 2u : 0u);
            if (!channels || out.width < desc.width || out.height < desc.height || desc.pitch < desc.width) {
                throw std::runtime_error("uncovered plane shape/format");
            }
            std::vector<uint8_t> bytes(size_t(desc.width) * desc.height * channels);
            std::vector<uint32_t> raw(size_t(desc.width) * desc.height * channels);
            if (out.format == VK_FORMAT_R8_UINT || out.format == VK_FORMAT_R8G8_UINT) {
                const auto native_bytes = e3_read_native_uint_image(ctx.device, ctx.physical, ctx.queue, ctx.command_pool, out, channels);
                for (unsigned y = 0; y < desc.height; ++y) {
                    for (unsigned x = 0; x < desc.width; ++x) {
                        for (unsigned c = 0; c < channels; ++c) {
                            const uint8_t v = native_bytes[(size_t(y) * out.width + x) * channels + c];
                            const auto at = (size_t(y) * desc.width + x) * channels + c;
                            bytes[at] = v;
                            raw[at] = uint32_t(v);
                        }
                    }
                }
            } else {
                const auto pixels = read_compute_uint_image(ctx.device, ctx.physical, ctx.queue, ctx.command_pool, out);
                for (unsigned y = 0; y < desc.height; ++y) {
                    for (unsigned x = 0; x < desc.width; ++x) {
                        for (unsigned c = 0; c < channels; ++c) {
                            const auto v = pixels[(size_t(y) * out.width + x) * 4 + c];
                            const auto at = (size_t(y) * desc.width + x) * channels + c;
                            raw[at] = v;
                            bytes[at] = uint8_t(std::min(v, 255u));
                        }
                    }
                }
            }
            const std::string digest8 = e3_fips_sha256_hex(bytes.data(), bytes.size());
            const std::string digest32 = e3_fips_sha256_hex(raw.data(), raw.size() * 4);
            std::string name = "plane-" + std::to_string(kv.first) + ".bin";
            e3_write(name, bytes.data(), bytes.size());
            meta << "plane\t" << name << "\t" << kv.first << "\t" << bytes.size()
                 << "\t" << desc.width << "\t" << desc.height << "\t" << desc.pitch
                 << "\t" << out.width << "\t" << out.height << "\t" << channels
                 << "\t" << unsigned(desc.data_format) << "\t" << unsigned(desc.num_format)
                 << "\t" << stop << "\t0\t" << digest8 << "\n";

            name = "plane32-" + std::to_string(kv.first) + ".bin";
            e3_write(name, raw.data(), raw.size() * 4);
            meta << "plane32\t" << name << "\t" << kv.first << "\t" << (raw.size() * 4)
                 << "\t" << desc.width << "\t" << desc.height << "\t" << desc.pitch
                 << "\t" << out.width << "\t" << out.height << "\t" << channels
                 << "\t" << unsigned(desc.data_format) << "\t" << unsigned(desc.num_format)
                 << "\t" << stop << "\t0\t" << digest32 << "\n";
        }
        meta.close();
        if (!meta) throw std::runtime_error("metadata write failed");
        std::cout << "E3_COMPLETE\n";
        return 0;
    } catch (const std::exception& e) {
        std::cerr << "E3_EXCEPTION " << e.what() << "\n";
        return 20;
    }
}
