// SPDX-License-Identifier: GPL-3.0-or-later
// Standalone PC Vulkan 1.3 harness for T8::FpsHud:
//   - Verifies FPS/ms smoothing, 250ms cadence, BGRA/RGBA packing, extent bounds (1080p, 720p, tiny 32x16),
//     and unsupported format rejection.
//   - Explicitly enables VK_LAYER_KHRONOS_validation (verified via vkEnumerateInstanceLayerProperties)
//     and installs a VK_EXT_debug_utils messenger with explicit error/warning counters (fails if layer
//     is absent or validation_errors > 0).
//   - Scope: validates real Vulkan 1.3 main vkCmdBlitImage + WAW pipelineBarrier2 + HUD
//     vkCmdCopyBufferToImage + readback (TRANSFER_SRC_OPTIMAL) on a 1920x1080 RGBA8 target.
//     PRESENT_SRC_KHR transition and WSI swapchain recreation are verified statically on
//     renderer/switch_videocore/abi/backend.cpp:83-95,206-216.

#include "t8_fps_hud.h"

#include <atomic>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <cstring>
#include <fstream>
#include <iostream>
#include <stdexcept>
#include <string>
#include <vector>

namespace {

struct ValidationCounters {
    std::atomic<uint32_t> errors{0};
    std::atomic<uint32_t> warnings{0};
};

VKAPI_ATTR VkBool32 VKAPI_CALL debug_utils_callback(
    VkDebugUtilsMessageSeverityFlagBitsEXT severity,
    VkDebugUtilsMessageTypeFlagsEXT /*type*/,
    const VkDebugUtilsMessengerCallbackDataEXT* data,
    void* user_data) {
    auto* counters = static_cast<ValidationCounters*>(user_data);
    if (severity & VK_DEBUG_UTILS_MESSAGE_SEVERITY_ERROR_BIT_EXT) {
        if (counters) counters->errors.fetch_add(1, std::memory_order_relaxed);
        std::cerr << "VK_VALIDATION_ERROR: " << (data && data->pMessage ? data->pMessage : "<null>") << "\n";
    } else if (severity & VK_DEBUG_UTILS_MESSAGE_SEVERITY_WARNING_BIT_EXT) {
        if (counters) counters->warnings.fetch_add(1, std::memory_order_relaxed);
        std::cerr << "VK_VALIDATION_WARNING: " << (data && data->pMessage ? data->pMessage : "<null>") << "\n";
    }
    return VK_FALSE;
}

void vk_check(VkResult r, const char* op) {
    if (r != VK_SUCCESS) {
        throw std::runtime_error(std::string(op) + " failed: VkResult=" + std::to_string(int(r)));
    }
}

bool has_instance_layer(const char* want) {
    uint32_t count = 0;
    vk_check(vkEnumerateInstanceLayerProperties(&count, nullptr), "vkEnumerateInstanceLayerProperties(count)");
    std::vector<VkLayerProperties> layers(count);
    vk_check(vkEnumerateInstanceLayerProperties(&count, layers.data()), "vkEnumerateInstanceLayerProperties");
    for (const auto& l : layers) {
        if (std::strcmp(l.layerName, want) == 0) return true;
    }
    return false;
}

bool has_instance_extension(const char* want) {
    uint32_t count = 0;
    vk_check(vkEnumerateInstanceExtensionProperties(nullptr, &count, nullptr),
             "vkEnumerateInstanceExtensionProperties(count)");
    std::vector<VkExtensionProperties> exts(count);
    vk_check(vkEnumerateInstanceExtensionProperties(nullptr, &count, exts.data()),
             "vkEnumerateInstanceExtensionProperties");
    for (const auto& e : exts) {
        if (std::strcmp(e.extensionName, want) == 0) return true;
    }
    return false;
}

uint32_t find_mem(VkPhysicalDevice phys, uint32_t bits, VkMemoryPropertyFlags want) {
    VkPhysicalDeviceMemoryProperties mp{};
    vkGetPhysicalDeviceMemoryProperties(phys, &mp);
    for (uint32_t i = 0; i < mp.memoryTypeCount; ++i) {
        if ((bits & (1u << i)) && (mp.memoryTypes[i].propertyFlags & want) == want) return i;
    }
    throw std::runtime_error("no matching Vulkan memory type");
}

struct Buf {
    VkBuffer buf = VK_NULL_HANDLE;
    VkDeviceMemory mem = VK_NULL_HANDLE;
    void* mapped = nullptr;
};

struct Img {
    VkImage img = VK_NULL_HANDLE;
    VkDeviceMemory mem = VK_NULL_HANDLE;
};

Buf make_buf(VkDevice dev, VkPhysicalDevice phys, VkDeviceSize sz, VkBufferUsageFlags usage) {
    Buf b;
    VkBufferCreateInfo ci{VK_STRUCTURE_TYPE_BUFFER_CREATE_INFO};
    ci.size = sz;
    ci.usage = usage;
    ci.sharingMode = VK_SHARING_MODE_EXCLUSIVE;
    vk_check(vkCreateBuffer(dev, &ci, nullptr, &b.buf), "vkCreateBuffer");
    VkMemoryRequirements req{};
    vkGetBufferMemoryRequirements(dev, b.buf, &req);
    VkMemoryAllocateInfo ai{VK_STRUCTURE_TYPE_MEMORY_ALLOCATE_INFO};
    ai.allocationSize = req.size;
    ai.memoryTypeIndex = find_mem(phys, req.memoryTypeBits,
                                  VK_MEMORY_PROPERTY_HOST_VISIBLE_BIT | VK_MEMORY_PROPERTY_HOST_COHERENT_BIT);
    vk_check(vkAllocateMemory(dev, &ai, nullptr, &b.mem), "vkAllocateMemory(buf)");
    vk_check(vkBindBufferMemory(dev, b.buf, b.mem, 0), "vkBindBufferMemory");
    vk_check(vkMapMemory(dev, b.mem, 0, sz, 0, &b.mapped), "vkMapMemory");
    return b;
}

Img make_img(VkDevice dev, VkPhysicalDevice phys, uint32_t w, uint32_t h, VkFormat fmt, VkImageUsageFlags usage) {
    Img im;
    VkImageCreateInfo ci{VK_STRUCTURE_TYPE_IMAGE_CREATE_INFO};
    ci.imageType = VK_IMAGE_TYPE_2D;
    ci.format = fmt;
    ci.extent = {w, h, 1};
    ci.mipLevels = 1;
    ci.arrayLayers = 1;
    ci.samples = VK_SAMPLE_COUNT_1_BIT;
    ci.tiling = VK_IMAGE_TILING_OPTIMAL;
    ci.usage = usage;
    ci.sharingMode = VK_SHARING_MODE_EXCLUSIVE;
    ci.initialLayout = VK_IMAGE_LAYOUT_UNDEFINED;
    vk_check(vkCreateImage(dev, &ci, nullptr, &im.img), "vkCreateImage");
    VkMemoryRequirements req{};
    vkGetImageMemoryRequirements(dev, im.img, &req);
    VkMemoryAllocateInfo ai{VK_STRUCTURE_TYPE_MEMORY_ALLOCATE_INFO};
    ai.allocationSize = req.size;
    ai.memoryTypeIndex = find_mem(phys, req.memoryTypeBits, VK_MEMORY_PROPERTY_DEVICE_LOCAL_BIT);
    vk_check(vkAllocateMemory(dev, &ai, nullptr, &im.mem), "vkAllocateMemory(img)");
    vk_check(vkBindImageMemory(dev, im.img, im.mem, 0), "vkBindImageMemory");
    return im;
}

void run_unit_checks() {
    // 1. Bounds check on 1080p, 720p, and tiny extent
    const auto r1080 = T8::FpsHud::ComputeRect({1920, 1080}, 16);
    if (!r1080.valid || r1080.scale != 3 || r1080.x + r1080.w > 1920 || r1080.y + r1080.h > 1080)
        throw std::runtime_error("1080p HudRect invalid");
    const auto r720 = T8::FpsHud::ComputeRect({1280, 720}, 16);
    if (!r720.valid || r720.scale != 3 || r720.x + r720.w > 1280 || r720.y + r720.h > 720)
        throw std::runtime_error("720p HudRect invalid");
    const auto rtiny = T8::FpsHud::ComputeRect({32, 16}, 16);
    if (rtiny.valid)
        throw std::runtime_error("tiny 32x16 extent must safely skip HUD");

    // 2. BGRA vs RGBA packing + 250ms update window
    std::vector<uint8_t> buf_rgba(T8::FpsHud::kStagingBytes, 0);
    std::vector<uint8_t> buf_bgra(T8::FpsHud::kStagingBytes, 0);
    T8::FpsHud::State st_rgba{}, st_bgra{};
    uint64_t t_ns = 1'000'000'000ull;
    // Simulate 4 frames at 81.2ms each (~12.315 FPS) -> elapsed 324.8ms >= 250ms
    for (int f = 0; f < 5; ++f) {
        st_rgba.UpdateAndRasterize(t_ns, {1920, 1080}, VK_FORMAT_R8G8B8A8_UNORM, buf_rgba.data());
        st_bgra.UpdateAndRasterize(t_ns, {1920, 1080}, VK_FORMAT_B8G8R8A8_UNORM, buf_bgra.data());
        t_ns += 81'200'000ull;
    }
    if (std::string(st_rgba.text).find("FPS 12.3") == std::string::npos ||
        std::string(st_rgba.text).find("81.2ms") == std::string::npos) {
        throw std::runtime_error(std::string("unexpected HUD text: ") + st_rgba.text);
    }
    // Verify R and B swapped between RGBA and BGRA
    bool saw_fg = false;
    for (size_t i = 0; i < size_t(st_rgba.cached_rect.w) * st_rgba.cached_rect.h * 4; i += 4) {
        if (buf_rgba[i + 0] != buf_bgra[i + 2] || buf_rgba[i + 1] != buf_bgra[i + 1] || buf_rgba[i + 2] != buf_bgra[i + 0]) {
            throw std::runtime_error("RGBA vs BGRA swizzle mismatch");
        }
        if (buf_rgba[i + 1] == 255 && buf_rgba[i + 0] == 140) saw_fg = true;
    }
    if (!saw_fg) throw std::runtime_error("no foreground glyph pixels rasterized");

    // 3. Unsupported format safely returns false
    if (st_rgba.UpdateAndRasterize(t_ns, {1920, 1080}, VK_FORMAT_A2R10G10B10_UNORM_PACK32, buf_rgba.data())) {
        throw std::runtime_error("unsupported 10-bit format must skip HUD");
    }
    std::cout << "HUD_UNIT_PASS text=\"" << st_rgba.text << "\" rect=" << st_rgba.cached_rect.x << ","
              << st_rgba.cached_rect.y << "," << st_rgba.cached_rect.w << "x" << st_rgba.cached_rect.h << "\n";
}

} // namespace

int main(int argc, char** argv) {
    try {
        const std::string out_raw = (argc > 1) ? argv[1] : "fps_hud_1080p.rgba";
        run_unit_checks();

        // Explicitly require VK_LAYER_KHRONOS_validation and VK_EXT_debug_utils
        static constexpr const char* kValidationLayer = "VK_LAYER_KHRONOS_validation";
        if (!has_instance_layer(kValidationLayer)) {
            throw std::runtime_error("required Vulkan layer missing: VK_LAYER_KHRONOS_validation");
        }
        if (!has_instance_extension(VK_EXT_DEBUG_UTILS_EXTENSION_NAME)) {
            throw std::runtime_error("required Vulkan extension missing: VK_EXT_debug_utils");
        }

        ValidationCounters val_counters{};
        VkDebugUtilsMessengerCreateInfoEXT dbg_ci{VK_STRUCTURE_TYPE_DEBUG_UTILS_MESSENGER_CREATE_INFO_EXT};
        dbg_ci.messageSeverity = VK_DEBUG_UTILS_MESSAGE_SEVERITY_WARNING_BIT_EXT |
                                 VK_DEBUG_UTILS_MESSAGE_SEVERITY_ERROR_BIT_EXT;
        dbg_ci.messageType = VK_DEBUG_UTILS_MESSAGE_TYPE_GENERAL_BIT_EXT |
                             VK_DEBUG_UTILS_MESSAGE_TYPE_VALIDATION_BIT_EXT |
                             VK_DEBUG_UTILS_MESSAGE_TYPE_PERFORMANCE_BIT_EXT;
        dbg_ci.pfnUserCallback = debug_utils_callback;
        dbg_ci.pUserData = &val_counters;

        const char* enabled_layers[] = {kValidationLayer};
        const char* enabled_exts[] = {VK_EXT_DEBUG_UTILS_EXTENSION_NAME};

        // Create real Vulkan 1.3 context (synchronization2 enabled, matching backend.cpp)
        VkApplicationInfo app{VK_STRUCTURE_TYPE_APPLICATION_INFO};
        app.pApplicationName = "fps_hud_vulkan_test";
        app.apiVersion = VK_API_VERSION_1_3;
        VkInstanceCreateInfo ici{VK_STRUCTURE_TYPE_INSTANCE_CREATE_INFO};
        ici.pNext = &dbg_ci;
        ici.pApplicationInfo = &app;
        ici.enabledLayerCount = 1;
        ici.ppEnabledLayerNames = enabled_layers;
        ici.enabledExtensionCount = 1;
        ici.ppEnabledExtensionNames = enabled_exts;
        VkInstance inst = VK_NULL_HANDLE;
        vk_check(vkCreateInstance(&ici, nullptr, &inst), "vkCreateInstance");

        auto fn_create_dbg = reinterpret_cast<PFN_vkCreateDebugUtilsMessengerEXT>(
            vkGetInstanceProcAddr(inst, "vkCreateDebugUtilsMessengerEXT"));
        auto fn_destroy_dbg = reinterpret_cast<PFN_vkDestroyDebugUtilsMessengerEXT>(
            vkGetInstanceProcAddr(inst, "vkDestroyDebugUtilsMessengerEXT"));
        if (!fn_create_dbg || !fn_destroy_dbg) {
            vkDestroyInstance(inst, nullptr);
            throw std::runtime_error("VK_EXT_debug_utils entry points unavailable");
        }
        VkDebugUtilsMessengerEXT dbg_messenger = VK_NULL_HANDLE;
        vk_check(fn_create_dbg(inst, &dbg_ci, nullptr, &dbg_messenger), "vkCreateDebugUtilsMessengerEXT");

        uint32_t nphys = 0;
        vk_check(vkEnumeratePhysicalDevices(inst, &nphys, nullptr), "vkEnumeratePhysicalDevices");
        if (!nphys) throw std::runtime_error("no Vulkan GPU");
        std::vector<VkPhysicalDevice> phys_list(nphys);
        vk_check(vkEnumeratePhysicalDevices(inst, &nphys, phys_list.data()), "vkEnumeratePhysicalDevices");
        VkPhysicalDevice phys = phys_list[0];

        uint32_t nq = 0;
        vkGetPhysicalDeviceQueueFamilyProperties(phys, &nq, nullptr);
        std::vector<VkQueueFamilyProperties> qprops(nq);
        vkGetPhysicalDeviceQueueFamilyProperties(phys, &nq, qprops.data());
        uint32_t qf = 0;
        for (uint32_t i = 0; i < nq; ++i) {
            if (qprops[i].queueFlags & VK_QUEUE_GRAPHICS_BIT) { qf = i; break; }
        }

        float prio = 1.0f;
        VkDeviceQueueCreateInfo qci{VK_STRUCTURE_TYPE_DEVICE_QUEUE_CREATE_INFO};
        qci.queueFamilyIndex = qf;
        qci.queueCount = 1;
        qci.pQueuePriorities = &prio;

        VkPhysicalDeviceVulkan13Features f13{VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_VULKAN_1_3_FEATURES};
        f13.synchronization2 = VK_TRUE;
        VkDeviceCreateInfo dci{VK_STRUCTURE_TYPE_DEVICE_CREATE_INFO};
        dci.pNext = &f13;
        dci.queueCreateInfoCount = 1;
        dci.pQueueCreateInfos = &qci;
        VkDevice dev = VK_NULL_HANDLE;
        vk_check(vkCreateDevice(phys, &dci, nullptr, &dev), "vkCreateDevice");
        VkQueue queue = VK_NULL_HANDLE;
        vkGetDeviceQueue(dev, qf, 0, &queue);

        VkCommandPoolCreateInfo cpci{VK_STRUCTURE_TYPE_COMMAND_POOL_CREATE_INFO};
        cpci.queueFamilyIndex = qf;
        VkCommandPool pool = VK_NULL_HANDLE;
        vk_check(vkCreateCommandPool(dev, &cpci, nullptr, &pool), "vkCreateCommandPool");

        const uint32_t W = 1920, H = 1080;
        const VkDeviceSize frame_bytes = VkDeviceSize(W) * H * 4;

        // Build synthetic 1080p background (deep space blue/cyan gradient)
        Buf src_buf = make_buf(dev, phys, frame_bytes, VK_BUFFER_USAGE_TRANSFER_SRC_BIT);
        auto* sp = static_cast<uint8_t*>(src_buf.mapped);
        for (uint32_t y = 0; y < H; ++y) {
            for (uint32_t x = 0; x < W; ++x) {
                const size_t off = (size_t(y) * W + x) * 4;
                sp[off + 0] = uint8_t(24 + (x * 80) / W);
                sp[off + 1] = uint8_t(36 + (y * 90) / H);
                sp[off + 2] = uint8_t(70 + ((x + y) * 110) / (W + H));
                sp[off + 3] = 255;
            }
        }

        Img src_img = make_img(dev, phys, W, H, VK_FORMAT_R8G8B8A8_UNORM,
                               VK_IMAGE_USAGE_TRANSFER_DST_BIT | VK_IMAGE_USAGE_TRANSFER_SRC_BIT);
        Img swap_img = make_img(dev, phys, W, H, VK_FORMAT_R8G8B8A8_UNORM,
                                VK_IMAGE_USAGE_TRANSFER_DST_BIT | VK_IMAGE_USAGE_TRANSFER_SRC_BIT);
        Buf hud_buf = make_buf(dev, phys, T8::FpsHud::kStagingBytes, VK_BUFFER_USAGE_TRANSFER_SRC_BIT);
        Buf dst_buf = make_buf(dev, phys, frame_bytes, VK_BUFFER_USAGE_TRANSFER_DST_BIT);

        // Prepare HUD state at ~12.3 FPS (81.2ms)
        T8::FpsHud::State hud{};
        uint64_t t_ns = 1'000'000'000ull;
        for (int f = 0; f < 5; ++f) {
            hud.UpdateAndRasterize(t_ns, {W, H}, VK_FORMAT_R8G8B8A8_UNORM, static_cast<uint8_t*>(hud_buf.mapped));
            t_ns += 81'200'000ull;
        }
        if (!hud.cached_rect.valid) throw std::runtime_error("HUD rect invalid on 1080p");

        VkCommandBufferAllocateInfo cbai{VK_STRUCTURE_TYPE_COMMAND_BUFFER_ALLOCATE_INFO};
        cbai.commandPool = pool;
        cbai.level = VK_COMMAND_BUFFER_LEVEL_PRIMARY;
        cbai.commandBufferCount = 1;
        VkCommandBuffer cmd = VK_NULL_HANDLE;
        vk_check(vkAllocateCommandBuffers(dev, &cbai, &cmd), "vkAllocateCommandBuffers");
        VkCommandBufferBeginInfo bi{VK_STRUCTURE_TYPE_COMMAND_BUFFER_BEGIN_INFO};
        bi.flags = VK_COMMAND_BUFFER_USAGE_ONE_TIME_SUBMIT_BIT;
        vk_check(vkBeginCommandBuffer(cmd, &bi), "vkBeginCommandBuffer");

        auto transit = [&](VkImage image, VkImageLayout old_l, VkImageLayout new_l,
                           VkPipelineStageFlags2 src_s, VkAccessFlags2 src_a,
                           VkPipelineStageFlags2 dst_s, VkAccessFlags2 dst_a) {
            VkImageMemoryBarrier2 b{VK_STRUCTURE_TYPE_IMAGE_MEMORY_BARRIER_2};
            b.srcStageMask = src_s; b.srcAccessMask = src_a;
            b.dstStageMask = dst_s; b.dstAccessMask = dst_a;
            b.oldLayout = old_l; b.newLayout = new_l;
            b.srcQueueFamilyIndex = VK_QUEUE_FAMILY_IGNORED;
            b.dstQueueFamilyIndex = VK_QUEUE_FAMILY_IGNORED;
            b.image = image;
            b.subresourceRange = {VK_IMAGE_ASPECT_COLOR_BIT, 0, 1, 0, 1};
            VkDependencyInfo dep{VK_STRUCTURE_TYPE_DEPENDENCY_INFO};
            dep.imageMemoryBarrierCount = 1;
            dep.pImageMemoryBarriers = &b;
            vkCmdPipelineBarrier2(cmd, &dep);
        };

        // Upload src_img and transition to TRANSFER_SRC_OPTIMAL
        transit(src_img.img, VK_IMAGE_LAYOUT_UNDEFINED, VK_IMAGE_LAYOUT_TRANSFER_DST_OPTIMAL,
                VK_PIPELINE_STAGE_2_NONE, 0, VK_PIPELINE_STAGE_2_TRANSFER_BIT, VK_ACCESS_2_TRANSFER_WRITE_BIT);
        VkBufferImageCopy up{};
        up.imageSubresource = {VK_IMAGE_ASPECT_COLOR_BIT, 0, 0, 1};
        up.imageExtent = {W, H, 1};
        vkCmdCopyBufferToImage(cmd, src_buf.buf, src_img.img, VK_IMAGE_LAYOUT_TRANSFER_DST_OPTIMAL, 1, &up);
        transit(src_img.img, VK_IMAGE_LAYOUT_TRANSFER_DST_OPTIMAL, VK_IMAGE_LAYOUT_TRANSFER_SRC_OPTIMAL,
                VK_PIPELINE_STAGE_2_TRANSFER_BIT, VK_ACCESS_2_TRANSFER_WRITE_BIT,
                VK_PIPELINE_STAGE_2_TRANSFER_BIT, VK_ACCESS_2_TRANSFER_READ_BIT);

        // Blit + HUD overlay + readback (PRESENT_SRC_KHR and WSI recreation are verified statically on backend.cpp:83-95,206-216)
        transit(swap_img.img, VK_IMAGE_LAYOUT_UNDEFINED, VK_IMAGE_LAYOUT_TRANSFER_DST_OPTIMAL,
                VK_PIPELINE_STAGE_2_NONE, 0, VK_PIPELINE_STAGE_2_TRANSFER_BIT, VK_ACCESS_2_TRANSFER_WRITE_BIT);
        VkImageBlit blit{};
        blit.srcSubresource = {VK_IMAGE_ASPECT_COLOR_BIT, 0, 0, 1};
        blit.dstSubresource = {VK_IMAGE_ASPECT_COLOR_BIT, 0, 0, 1};
        blit.srcOffsets[1] = {int32_t(W), int32_t(H), 1};
        blit.dstOffsets[1] = {int32_t(W), int32_t(H), 1};
        vkCmdBlitImage(cmd, src_img.img, VK_IMAGE_LAYOUT_TRANSFER_SRC_OPTIMAL,
                       swap_img.img, VK_IMAGE_LAYOUT_TRANSFER_DST_OPTIMAL, 1, &blit, VK_FILTER_LINEAR);
        T8::FpsHud::RecordOverlay(cmd, hud_buf.buf, swap_img.img, hud.cached_rect);
        transit(swap_img.img, VK_IMAGE_LAYOUT_TRANSFER_DST_OPTIMAL, VK_IMAGE_LAYOUT_TRANSFER_SRC_OPTIMAL,
                VK_PIPELINE_STAGE_2_TRANSFER_BIT, VK_ACCESS_2_TRANSFER_WRITE_BIT,
                VK_PIPELINE_STAGE_2_TRANSFER_BIT, VK_ACCESS_2_TRANSFER_READ_BIT);
        vkCmdCopyImageToBuffer(cmd, swap_img.img, VK_IMAGE_LAYOUT_TRANSFER_SRC_OPTIMAL, dst_buf.buf, 1, &up);
        VkMemoryBarrier2 hmb{VK_STRUCTURE_TYPE_MEMORY_BARRIER_2};
        hmb.srcStageMask = VK_PIPELINE_STAGE_2_TRANSFER_BIT;
        hmb.srcAccessMask = VK_ACCESS_2_TRANSFER_WRITE_BIT;
        hmb.dstStageMask = VK_PIPELINE_STAGE_2_HOST_BIT;
        hmb.dstAccessMask = VK_ACCESS_2_HOST_READ_BIT;
        VkDependencyInfo hdep{VK_STRUCTURE_TYPE_DEPENDENCY_INFO};
        hdep.memoryBarrierCount = 1;
        hdep.pMemoryBarriers = &hmb;
        vkCmdPipelineBarrier2(cmd, &hdep);
        vk_check(vkEndCommandBuffer(cmd), "vkEndCommandBuffer");

        VkSubmitInfo si{VK_STRUCTURE_TYPE_SUBMIT_INFO};
        si.commandBufferCount = 1;
        si.pCommandBuffers = &cmd;
        vk_check(vkQueueSubmit(queue, 1, &si, VK_NULL_HANDLE), "vkQueueSubmit");
        vk_check(vkQueueWaitIdle(queue), "vkQueueWaitIdle");

        // Verify readback pixels: HUD region has dark box + bright glyphs; outside HUD matches background!
        const auto* dp = static_cast<const uint8_t*>(dst_buf.mapped);
        size_t hud_bg = 0, hud_fg = 0, hud_border = 0, outside_diff = 0;
        const auto& r = hud.cached_rect;
        for (uint32_t y = 0; y < H; ++y) {
            for (uint32_t x = 0; x < W; ++x) {
                const size_t off = (size_t(y) * W + x) * 4;
                const bool in_hud = (x >= r.x && x < r.x + r.w && y >= r.y && y < r.y + r.h);
                if (in_hud) {
                    if (dp[off] == 140 && dp[off + 1] == 255 && dp[off + 2] == 150) ++hud_fg;
                    else if (dp[off] == 12 && dp[off + 1] == 14 && dp[off + 2] == 18) ++hud_bg;
                    else if (dp[off] == 72 && dp[off + 1] == 84 && dp[off + 2] == 98) ++hud_border;
                } else {
                    if (dp[off] != sp[off] || dp[off + 1] != sp[off + 1] || dp[off + 2] != sp[off + 2]) ++outside_diff;
                }
            }
        }
        if (hud_fg < 1000 || hud_bg < 5000 || hud_border == 0 || outside_diff != 0) {
            throw std::runtime_error("HUD readback verification failed: fg=" + std::to_string(hud_fg) +
                                     " bg=" + std::to_string(hud_bg) + " border=" + std::to_string(hud_border) +
                                     " outside_diff=" + std::to_string(outside_diff));
        }

        std::ofstream out(out_raw, std::ios::binary);
        out.write(reinterpret_cast<const char*>(dp), static_cast<std::streamsize>(frame_bytes));
        out.close();
        if (!out) throw std::runtime_error("failed to write " + out_raw);

        auto free_buf = [&](Buf& b) {
            if (b.mapped) vkUnmapMemory(dev, b.mem);
            if (b.buf) vkDestroyBuffer(dev, b.buf, nullptr);
            if (b.mem) vkFreeMemory(dev, b.mem, nullptr);
        };
        auto free_img = [&](Img& im) {
            if (im.img) vkDestroyImage(dev, im.img, nullptr);
            if (im.mem) vkFreeMemory(dev, im.mem, nullptr);
        };
        vkFreeCommandBuffers(dev, pool, 1, &cmd);
        free_buf(src_buf); free_buf(hud_buf); free_buf(dst_buf);
        free_img(src_img); free_img(swap_img);
        vkDestroyCommandPool(dev, pool, nullptr);
        vkDestroyDevice(dev, nullptr);
        fn_destroy_dbg(inst, dbg_messenger, nullptr);
        vkDestroyInstance(inst, nullptr);

        const uint32_t errs = val_counters.errors.load(std::memory_order_relaxed);
        const uint32_t warns = val_counters.warnings.load(std::memory_order_relaxed);
        std::cout << "HUD_VALIDATION validation_layer_active=1 debug_utils_active=1 validation_errors="
                  << errs << " validation_warnings=" << warns << "\n";
        std::cout << "HUD_VULKAN_PASS fg=" << hud_fg << " bg=" << hud_bg
                  << " border=" << hud_border << " outside_diff=" << outside_diff << "\n";
        if (errs > 0) {
            throw std::runtime_error("Vulkan validation reported errors: " + std::to_string(errs));
        }
        return 0;
    } catch (const std::exception& e) {
        std::cerr << "HUD_TEST_FAIL: " << e.what() << "\n";
        return 1;
    }
}
