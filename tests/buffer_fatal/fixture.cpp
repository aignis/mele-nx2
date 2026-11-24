// SPDX-License-Identifier: GPL-2.0-or-later
#include <cassert>
#include <cerrno>
#include <cstdint>
#include <cstring>
#include <cstdlib>
#include <fcntl.h>
#include <sys/mman.h>
#include <sys/resource.h>
#include <unistd.h>
#include "generated_unique.inc"
VULKAN_HPP_DEFAULT_DISPATCH_LOADER_DYNAMIC_STORAGE
struct State { int attempts, queries, destroys, returned, published, used, sync_attempts,
                   sync_completed, empty_at_stop, live; };
static State* state;
static VideoCore::UniqueBuffer* active_buffer;
static bool fail_vma;
extern "C" const char* lift_session_build() { return "0123456789abcdef0123456789abcdef"; }
extern "C" const char* lift_session_run() { return "11111111111111112222222222222222"; }
extern "C" int __real_fsync(int);
extern "C" ssize_t __real_write(int,const void*,size_t);
extern "C" [[noreturn]] void __real_abort();
extern "C" int __wrap_fsync(int fd) {
    ++state->sync_attempts;
    if (state->sync_attempts == 1) { errno=EINTR; return -1; }
    const int result=__real_fsync(fd); if (!result) ++state->sync_completed;
    return result;
}
extern "C" ssize_t __wrap_write(int fd,const void* p,size_t n) {
    static bool interrupted=false;
    if (!interrupted) { interrupted=true; errno=EINTR; return -1; }
    return __real_write(fd,p,n>7?7:n);
}
extern "C" [[noreturn]] void __wrap_abort() {
    state->empty_at_stop = !active_buffer->buffer && !active_buffer->allocation &&
                           active_buffer->bda_addr == 0;
    __real_abort();
}
extern "C" VkResult vmaCreateBuffer(VmaAllocator,const VkBufferCreateInfo*,
    const VmaAllocationCreateInfo*,VkBuffer* buffer,VmaAllocation* allocation,VmaAllocationInfo*) {
    ++state->attempts;
    if (fail_vma) return VK_ERROR_OUT_OF_HOST_MEMORY;
    *buffer=(VkBuffer)(uintptr_t)2; *allocation=(VmaAllocation)(uintptr_t)3;
    ++state->live; return VK_SUCCESS;
}
extern "C" void vmaDestroyBuffer(VmaAllocator,VkBuffer buffer,VmaAllocation allocation) {
    assert(buffer==(VkBuffer)(uintptr_t)2 && allocation==(VmaAllocation)(uintptr_t)3);
    ++state->destroys; --state->live;
}
static VkDeviceAddress VKAPI_CALL zero_bda(VkDevice,const VkBufferDeviceAddressInfo*) {
    ++state->queries; return 0;
}
extern "C" void vmaGetPhysicalDeviceProperties(VmaAllocator,const VkPhysicalDeviceProperties** out) {
    static VkPhysicalDeviceProperties properties{};properties.limits.maxMemoryAllocationCount=4096;*out=&properties;
}
extern "C" void vmaGetMemoryProperties(VmaAllocator,const VkPhysicalDeviceMemoryProperties** out) {
    static VkPhysicalDeviceMemoryProperties properties{};properties.memoryHeapCount=1;*out=&properties;
}
extern "C" void vmaCalculateStatistics(VmaAllocator,VmaTotalStatistics* out) { std::memset(out,0,sizeof(*out)); }
extern "C" void vmaGetHeapBudgets(VmaAllocator,VmaBudget* out) {std::memset(out,0,sizeof(VmaBudget)*VK_MAX_MEMORY_HEAPS);}
int main(int argc,char** argv) {
    assert(argc==3); rlimit core{0,0};setrlimit(RLIMIT_CORE,&core);
    int descriptor=open(argv[2],O_RDWR|O_CREAT|O_TRUNC,0600);assert(descriptor>=0);
    assert(!ftruncate(descriptor,sizeof(State)));
    state=(State*)mmap(nullptr,sizeof(State),PROT_READ|PROT_WRITE,MAP_SHARED,descriptor,0);assert(state!=MAP_FAILED);
    fail_vma=std::strcmp(argv[1],"vma")==0;
    VULKAN_HPP_DEFAULT_DISPATCHER.vkGetBufferDeviceAddress=zero_bda;
    auto allocator=(VmaAllocator)(uintptr_t)1;auto device=vk::Device{(VkDevice)(uintptr_t)1};
    t8_buffer_diag_init(allocator,(VkDevice)device,0,0,nullptr);
    VideoCore::UniqueBuffer buffer(device,allocator);active_buffer=&buffer;
    vk::BufferCreateInfo ci{.size=4096,.usage=vk::BufferUsageFlagBits::eShaderDeviceAddress};
    (void)buffer.Create(ci,VideoCore::MemoryUsage::DeviceLocal,nullptr);
    ++state->returned;
    // Poisoned post-Create caller probes, deliberately unreachable on failure.
    ++state->published; ++state->used;
    return 0;
}
