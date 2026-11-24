// SPDX-License-Identifier: GPL-2.0-or-later
// Real UniqueBuffer methods, with a counting VMA destroy boundary; no Vulkan device required.
#include "video_core/buffer_cache/buffer.h"
#include <vk_mem_alloc.h>
#include <cstdio>
#include <cstdint>
#include <utility>

static unsigned destroyed[8], bad_destroy;
extern "C" VKAPI_ATTR void VKAPI_CALL vmaDestroyBuffer(VmaAllocator allocator, VkBuffer buffer, VmaAllocation allocation) {
    auto id = reinterpret_cast<uintptr_t>(buffer);
    if (id < 8) ++destroyed[id];
    if (reinterpret_cast<uintptr_t>(allocator)!=id+48 || reinterpret_cast<uintptr_t>(allocation)!=id+16) ++bad_destroy;
}
static vk::Device dev(uintptr_t n) { return vk::Device(reinterpret_cast<VkDevice>(n)); }
static VmaAllocator alloc(uintptr_t n) { return reinterpret_cast<VmaAllocator>(n); }
static VmaAllocation allocation(uintptr_t n) { return reinterpret_cast<VmaAllocation>(n); }
static vk::Buffer handle(uintptr_t n) { return vk::Buffer(reinterpret_cast<VkBuffer>(n)); }
static void set(VideoCore::UniqueBuffer& b, uintptr_t id) {
    b.allocation=allocation(id+16); b.buffer=handle(id); b.bda_addr=id*4096;
}
static bool empty(const VideoCore::UniqueBuffer& b) {
    return !b.buffer && !b.allocator && !b.allocation && b.bda_addr==0;
}
static bool equals(const VideoCore::UniqueBuffer& b, uintptr_t id) {
    return b.device==dev(id+32) && b.allocator==alloc(id+48) && b.allocation==allocation(id+16)
        && b.buffer==handle(id) && b.bda_addr==id*4096;
}
static bool test_construct() {
    bool ok;
    { VideoCore::UniqueBuffer src(dev(33),alloc(49));set(src,1);
      VideoCore::UniqueBuffer dst(std::move(src));ok=equals(dst,1) && empty(src); }
    return ok && destroyed[1]==1;
}
static bool test_assign() {
    bool ok;
    { VideoCore::UniqueBuffer src(dev(34),alloc(50));set(src,2);
      VideoCore::UniqueBuffer dst(dev(35),alloc(51));set(dst,3);
      dst=std::move(src);ok=equals(dst,2) && empty(src) && destroyed[3]==1; }
    return ok && destroyed[2]==1 && destroyed[3]==1;
}
static bool test_self_move() {
    bool ok;
    { VideoCore::UniqueBuffer b(dev(36),alloc(52));set(b,4);
      auto* same=&b;b=std::move(*same);ok=equals(b,4) && destroyed[4]==0; }
    return ok && destroyed[4]==1;
}
int main() {
    const bool a=test_construct(),b=test_assign(),c=test_self_move();
    std::printf("MOVE_CONSTRUCT_%s\nMOVE_ASSIGN_OCCUPIED_%s\nSELF_MOVE_%s\n",a?"PASS":"FAIL",b?"PASS":"FAIL",c?"PASS":"FAIL");
    std::printf("DESTROY_COUNTS source1=%u source2=%u previous3=%u self4=%u\n",destroyed[1],destroyed[2],destroyed[3],destroyed[4]);
    std::printf("BAD_DESTROY_TUPLES=%u\n",bad_destroy);
    return a && b && c && bad_destroy==0 ? 0 : 1;
}
