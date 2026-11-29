// SPDX-License-Identifier: GPL-2.0-or-later
// T1076 Vulkan glue for the breadcrumb ring. Include after the Vulkan-Hpp dispatcher
// is available (vk_scheduler.cpp). Explicit opt-in: the ring stays disarmed unless
// the enable file exists when the first marked operation is recorded.
#pragma once
#include "t1076_breadcrumbs.h"
#include <chrono>
#include <mutex>
#include <sys/stat.h>
#include <vulkan/vulkan.h>

extern "C" void lift_overlay_log(const char*, ...) __attribute__((weak));

namespace T1076 {

#ifndef T1076_ENABLE_PATH
#define T1076_ENABLE_PATH "sdmc:/switch/me1-breadcrumbs.enable"
#endif

inline std::mutex mu;                 // producers only; the fatal path never takes it
inline std::atomic<int> state{0};     // 0 not evaluated, 1 armed, 2 off (no opt-in or attach failed)
inline const void* owner = nullptr;   // the scheduler that owns the ring
inline uint64_t queue_handle = 0;
inline VkBuffer marker_buf = VK_NULL_HANDLE;
inline VkDeviceMemory marker_mem = VK_NULL_HANDLE;

inline uint64_t NowNs() {
    return uint64_t(std::chrono::duration_cast<std::chrono::nanoseconds>(std::chrono::steady_clock::now().time_since_epoch()).count());
}

// Preallocated once: one 64 byte buffer in HOST_VISIBLE|HOST_COHERENT memory, persistently mapped.
inline bool Attach(VkDevice dev, VkPhysicalDevice phys, uint64_t queue, const void* scheduler) {
    auto& d = VULKAN_HPP_DEFAULT_DISPATCHER;
    auto fail = [&](const char* step, int rc) {
        g_ring.attach_rc.store(rc ? rc : -1);
        if (lift_overlay_log) lift_overlay_log("T1076_ATTACH_FAIL step=%s rc=%d", step, rc);
        if (marker_buf) { d.vkDestroyBuffer(dev, marker_buf, nullptr); marker_buf = VK_NULL_HANDLE; }
        return false;
    };
    VkBufferCreateInfo bi{VK_STRUCTURE_TYPE_BUFFER_CREATE_INFO};
    bi.size = 64;
    bi.usage = VK_BUFFER_USAGE_TRANSFER_DST_BIT;
    bi.sharingMode = VK_SHARING_MODE_EXCLUSIVE;
    VkResult rc = d.vkCreateBuffer(dev, &bi, nullptr, &marker_buf);
    if (rc != VK_SUCCESS) { marker_buf = VK_NULL_HANDLE; return fail("vkCreateBuffer", int(rc)); }
    VkMemoryRequirements req{};
    d.vkGetBufferMemoryRequirements(dev, marker_buf, &req);
    VkPhysicalDeviceMemoryProperties mp{};
    d.vkGetPhysicalDeviceMemoryProperties(phys, &mp);
    uint32_t type = UINT32_MAX;
    constexpr VkMemoryPropertyFlags want = VK_MEMORY_PROPERTY_HOST_VISIBLE_BIT | VK_MEMORY_PROPERTY_HOST_COHERENT_BIT;
    for (uint32_t i = 0; i < mp.memoryTypeCount; ++i)
        if ((req.memoryTypeBits & (1u << i)) && (mp.memoryTypes[i].propertyFlags & want) == want) { type = i; break; }
    if (type == UINT32_MAX) return fail("memory_type", -2);
    VkMemoryAllocateInfo ai{VK_STRUCTURE_TYPE_MEMORY_ALLOCATE_INFO, nullptr, req.size, type};
    rc = d.vkAllocateMemory(dev, &ai, nullptr, &marker_mem);
    if (rc != VK_SUCCESS) { marker_mem = VK_NULL_HANDLE; return fail("vkAllocateMemory", int(rc)); }
    rc = d.vkBindBufferMemory(dev, marker_buf, marker_mem, 0);
    if (rc != VK_SUCCESS) return fail("vkBindBufferMemory", int(rc));
    void* map = nullptr;
    rc = d.vkMapMemory(dev, marker_mem, 0, VK_WHOLE_SIZE, 0, &map);
    if (rc != VK_SUCCESS || !map) return fail("vkMapMemory", int(rc));
    std::memset(map, 0, 64);
    queue_handle = queue;
    owner = scheduler;
    g_ring.mem_type.store(type);
    g_ring.attach_rc.store(0);
    g_ring.Attach(static_cast<Marker*>(map), 1);
    if (lift_overlay_log) lift_overlay_log("T1076_ATTACH ok gen=1 mem_type=%u queue=%llx", type, (unsigned long long)queue);
    return true;
}

// Orders everything before it, writes the sequence, and makes it visible to the host.
inline void EmitMarker(VkCommandBuffer cmd, uint32_t seq) {
    auto& d = VULKAN_HPP_DEFAULT_DISPATCHER;
    VkMemoryBarrier2 before{VK_STRUCTURE_TYPE_MEMORY_BARRIER_2};
    before.srcStageMask = VK_PIPELINE_STAGE_2_ALL_COMMANDS_BIT;
    before.srcAccessMask = VK_ACCESS_2_MEMORY_WRITE_BIT | VK_ACCESS_2_MEMORY_READ_BIT;
    before.dstStageMask = VK_PIPELINE_STAGE_2_ALL_TRANSFER_BIT;
    before.dstAccessMask = VK_ACCESS_2_TRANSFER_WRITE_BIT;
    VkDependencyInfo dep{VK_STRUCTURE_TYPE_DEPENDENCY_INFO};
    dep.memoryBarrierCount = 1;
    dep.pMemoryBarriers = &before;
    d.vkCmdPipelineBarrier2(cmd, &dep);
    d.vkCmdFillBuffer(cmd, marker_buf, offsetof(Marker, confirmed), 4, seq);
    VkMemoryBarrier2 after{VK_STRUCTURE_TYPE_MEMORY_BARRIER_2};
    after.srcStageMask = VK_PIPELINE_STAGE_2_ALL_TRANSFER_BIT;
    after.srcAccessMask = VK_ACCESS_2_TRANSFER_WRITE_BIT;
    after.dstStageMask = VK_PIPELINE_STAGE_2_ALL_COMMANDS_BIT | VK_PIPELINE_STAGE_2_HOST_BIT;
    after.dstAccessMask = VK_ACCESS_2_MEMORY_READ_BIT | VK_ACCESS_2_MEMORY_WRITE_BIT | VK_ACCESS_2_HOST_READ_BIT;
    dep.pMemoryBarriers = &after;
    d.vkCmdPipelineBarrier2(cmd, &dep);
}

// True when `scheduler` owns an armed ring. Evaluates the opt-in once.
inline bool Claim(const void* scheduler, VkDevice dev, VkPhysicalDevice phys, uint64_t queue) {
    int st = state.load(std::memory_order_acquire);
    if (st == 2) return false;
    if (st == 0) {
        std::lock_guard<std::mutex> lock(mu);
        if (state.load(std::memory_order_relaxed) == 0) {
            struct stat sb;
            const bool optin = ::stat(T1076_ENABLE_PATH, &sb) == 0;
            g_ring.optin.store(optin ? 1 : 0);
            state.store(optin && dev && phys && Attach(dev, phys, queue, scheduler) ? 1 : 2, std::memory_order_release);
        }
        st = state.load(std::memory_order_acquire);
    }
    if (st != 1) return false;
    if (owner != scheduler) {
        g_ring.foreign.fetch_add(1, std::memory_order_relaxed);
        return false;
    }
    return true;
}

}  // namespace T1076
