// SPDX-License-Identifier: GPL-2.0-or-later
// Native Vulkan/VMA fixture for T249 M1 (not a guest replay). The marked
// PopPendingOperations and DeleteBuffer bodies are extracted verbatim from the
// emitted T249 sources by test_t249_oom.py; CreateWithRetry and the T196
// record are the production header/diagnostics. Real lavapipe GPU copies,
// timeline semaphore, VMA heap limit and vkFreeMemory interception.
#define VMA_IMPLEMENTATION
#include <vk_mem_alloc.h>
#include "t249_oom_retry.h"
#include <cstdio>
static unsigned raw_calls=0,never_calls=0,never_failures=0;
static VkResult CountedCreate(VmaAllocator a,const VkBufferCreateInfo* b,const VmaAllocationCreateInfo* c,VkBuffer* d,VmaAllocation* e,VmaAllocationInfo* f){
 ++raw_calls;auto result=vmaCreateBuffer(a,b,c,d,e,f);
 if(c->flags & VMA_ALLOCATION_CREATE_NEVER_ALLOCATE_BIT){++never_calls;if(result!=VK_SUCCESS)++never_failures;}
 return result;
}
#define vmaCreateBuffer CountedCreate
#include "m2_buffer_allocation.h"
#undef vmaCreateBuffer
#include "t196_buffer_diag.h"
#include "lift_session.h"
#include <cassert>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <functional>
#include <memory>
#include <mutex>
#include <queue>
#include <string>
#include <unordered_map>
#include <vector>
using u64 = uint64_t;
constexpr u64 MiB = 1024 * 1024;
#define CHECK(x) do { if (!(x)) { fprintf(stderr, "CHECK %s:%d %s\n", __FILE__, __LINE__, #x); std::abort(); } } while (0)
VkDevice device; VkQueue queue; VkSemaphore timeline, gate; VmaAllocator allocator; VkCommandPool command_pool;
struct Master {
    u64 known{}; u64 current{1};
    u64 KnownGpuTick() const { return known; }
    u64 CurrentTick() const { return current; }
    u64 NextTick() { return current++; }
    bool IsFree(u64 tick) const { return known >= tick; }
    VkSemaphore Handle() const { return timeline; }
    void Refresh() { CHECK(vkGetSemaphoreCounterValue(device, timeline, &known) == VK_SUCCESS); }
};
struct Pending { std::function<void()> callback; u64 gpu_tick; };
class Scheduler {
public:
    std::recursive_mutex pending_ops_mutex; std::queue<Pending> pending_ops; Master master_semaphore;
    static inline std::mutex submit_mutex;
    VkCommandBuffer current_cmdbuf{}; bool hold = false; unsigned submits = 0;
    Scheduler() { Begin(); }
    u64 CurrentTick() const { return master_semaphore.CurrentTick(); }
    Master* GetMasterSemaphore() { return &master_semaphore; }
    VkCommandBuffer CommandBuffer() const { return current_cmdbuf; }
    void DeferOperation(std::function<void()> fn) {
        std::unique_lock lk(pending_ops_mutex);
        pending_ops.push({std::move(fn), CurrentTick()});
    }
    void PopPendingOperations();
    void Flush() { SubmitExecution(); }
    void Begin() {
        VkCommandBufferAllocateInfo cai{VK_STRUCTURE_TYPE_COMMAND_BUFFER_ALLOCATE_INFO};
        cai.commandPool = command_pool; cai.commandBufferCount = 1;
        CHECK(vkAllocateCommandBuffers(device, &cai, &current_cmdbuf) == VK_SUCCESS);
        VkCommandBufferBeginInfo begin{VK_STRUCTURE_TYPE_COMMAND_BUFFER_BEGIN_INFO};
        CHECK(vkBeginCommandBuffer(current_cmdbuf, &begin) == VK_SUCCESS);
    }
    // Same order as the emitted SubmitExecution: scope, NextTick, submit, Refresh,
    // new command buffer, PopPendingOperations.
    void SubmitExecution() {
        std::scoped_lock lk{submit_mutex};
        T249::SubmitScope submit_scope;
        const u64 signal = master_semaphore.NextTick();
        CHECK(vkEndCommandBuffer(current_cmdbuf) == VK_SUCCESS);
        const u64 gate_value = 1; VkPipelineStageFlags stage = VK_PIPELINE_STAGE_ALL_COMMANDS_BIT;
        VkTimelineSemaphoreSubmitInfo ti{VK_STRUCTURE_TYPE_TIMELINE_SEMAPHORE_SUBMIT_INFO};
        ti.signalSemaphoreValueCount = 1; ti.pSignalSemaphoreValues = &signal;
        VkSubmitInfo si{VK_STRUCTURE_TYPE_SUBMIT_INFO}; si.pNext = &ti; si.commandBufferCount = 1;
        si.pCommandBuffers = &current_cmdbuf; si.signalSemaphoreCount = 1; si.pSignalSemaphores = &timeline;
        if (hold) {
            ti.waitSemaphoreValueCount = 1; ti.pWaitSemaphoreValues = &gate_value;
            si.waitSemaphoreCount = 1; si.pWaitSemaphores = &gate; si.pWaitDstStageMask = &stage;
        }
        CHECK(vkQueueSubmit(queue, 1, &si, VK_NULL_HANDLE) == VK_SUCCESS);
        ++submits;
        master_semaphore.Refresh();
        Begin();
        PopPendingOperations();
    }
    void Release() {
        if (!hold) return;
        VkSemaphoreSignalInfo signal{VK_STRUCTURE_TYPE_SEMAPHORE_SIGNAL_INFO}; signal.semaphore = gate; signal.value = 1;
        CHECK(vkSignalSemaphore(device, &signal) == VK_SUCCESS); hold = false;
    }
    void Finish() {
        const u64 tick = CurrentTick(); SubmitExecution();
        VkSemaphoreWaitInfo wi{VK_STRUCTURE_TYPE_SEMAPHORE_WAIT_INFO}; wi.semaphoreCount = 1; wi.pSemaphores = &timeline; wi.pValues = &tick;
        CHECK(vkWaitSemaphores(device, &wi, 10'000'000'000ull) == VK_SUCCESS);
        PopPendingOperations();
    }
};
// POP_BODY
struct BufferId { unsigned index; };
struct Buffer {
    VkBuffer handle{}; VmaAllocation allocation{}; u64 address{}, bytes{}; bool is_deleted = false;
    u64 SizeBytes() const { return bytes; } u64 CpuAddr() const { return address; }
    ~Buffer() { if (handle) vmaDestroyBuffer(allocator, handle, allocation); }
};
static VkResult RawCreate(Buffer& b, u64 address, u64 size) {
    b.address = address; b.bytes = size;
    VkBufferCreateInfo ci{VK_STRUCTURE_TYPE_BUFFER_CREATE_INFO}; ci.size = size;
    ci.usage = VK_BUFFER_USAGE_TRANSFER_SRC_BIT | VK_BUFFER_USAGE_TRANSFER_DST_BIT;
    VmaAllocationCreateInfo ai{};
    ai.flags = (M2_ENABLED ? 0 : VMA_ALLOCATION_CREATE_DEDICATED_MEMORY_BIT) | VMA_ALLOCATION_CREATE_WITHIN_BUDGET_BIT | VMA_ALLOCATION_CREATE_HOST_ACCESS_RANDOM_BIT;
    ai.usage = VMA_MEMORY_USAGE_AUTO_PREFER_DEVICE; ai.requiredFlags = VK_MEMORY_PROPERTY_HOST_VISIBLE_BIT;
    t196_vma_begin(size);
    const VkResult r = M2_ENABLED ? M2::CreateBuffer(allocator, &ci, &ai, &b.handle, &b.allocation, nullptr) : vmaCreateBuffer(allocator, &ci, &ai, &b.handle, &b.allocation, nullptr);
    t196_vma_end(r);
    return r;
}
static VkResult Wait(u64 tick, u64 timeout_ns) {
    VkSemaphoreWaitInfo wi{VK_STRUCTURE_TYPE_SEMAPHORE_WAIT_INFO}; wi.semaphoreCount = 1; wi.pSemaphores = &timeline; wi.pValues = &tick;
    return vkWaitSemaphores(device, &wi, timeout_ns);
}
// Same structure as patched UniqueBuffer::Create: attempt + bounded wait.
static VkResult Create(Scheduler* scheduler, Buffer& b, u64 address, u64 size) {
    return T249::CreateWithRetry(scheduler, allocator, size, [&] { return RawCreate(b, address, size); }, Wait);
}
struct Slots {
    std::unordered_map<unsigned, std::unique_ptr<Buffer>> values;
    Buffer& operator[](BufferId id) { return *values.at(id.index); }
    void erase(BufferId id) { CHECK(values.erase(id.index) == 1); }
};
struct BufferCache {
    Scheduler& scheduler; Slots slot_buffers; std::unordered_map<u64, unsigned> owners;
    explicit BufferCache(Scheduler& s) : scheduler(s) {}
    void Unregister(BufferId id) { auto& b = slot_buffers[id]; CHECK(owners.at(b.CpuAddr()) == id.index); owners.erase(b.CpuAddr()); }
    void DeleteBuffer(BufferId);
    Buffer& Add(unsigned id, u64 address, u64 size) {
        auto b = std::make_unique<Buffer>(); CHECK(Create(&scheduler, *b, address, size) == VK_SUCCESS);
        auto& ref = *b; slot_buffers.values.emplace(id, std::move(b)); owners[address] = id;
        t196_lifetime("create", id, address, size, scheduler.CurrentTick(), scheduler.master_semaphore.known, 0);
        return ref;
    }
};
// DELETE_BODY
static void Fill(Buffer& b, unsigned char v) { void* d; CHECK(vmaMapMemory(allocator, b.allocation, &d) == VK_SUCCESS); memset(d, v, b.bytes); vmaFlushAllocation(allocator, b.allocation, 0, VK_WHOLE_SIZE); vmaUnmapMemory(allocator, b.allocation); }
static bool Equals(Buffer& b, unsigned char v, u64 off, u64 n) {
    void* d; CHECK(vmaMapMemory(allocator, b.allocation, &d) == VK_SUCCESS); vmaInvalidateAllocation(allocator, b.allocation, 0, VK_WHOLE_SIZE);
    bool eq = true; for (u64 i = off; i < off + n; ++i) eq &= static_cast<unsigned char*>(d)[i] == v;
    vmaUnmapMemory(allocator, b.allocation); return eq;
}
static void Copy(Scheduler& s, Buffer& from, Buffer& to, u64 n) {
    VkBufferCopy c{0, 0, n}; vkCmdCopyBuffer(s.CommandBuffer(), from.handle, to.handle, 1, &c);
    VkMemoryBarrier mb{VK_STRUCTURE_TYPE_MEMORY_BARRIER}; mb.srcAccessMask = VK_ACCESS_TRANSFER_WRITE_BIT;
    mb.dstAccessMask = VK_ACCESS_TRANSFER_READ_BIT | VK_ACCESS_TRANSFER_WRITE_BIT | VK_ACCESS_HOST_READ_BIT;
    vkCmdPipelineBarrier(s.CommandBuffer(), VK_PIPELINE_STAGE_TRANSFER_BIT, VK_PIPELINE_STAGE_TRANSFER_BIT | VK_PIPELINE_STAGE_HOST_BIT, 0, 1, &mb, 0, nullptr, 0, nullptr);
}
static void Setup(u64 budget) {
    VkApplicationInfo app{VK_STRUCTURE_TYPE_APPLICATION_INFO}; app.apiVersion = VK_API_VERSION_1_2;
    VkInstanceCreateInfo ici{VK_STRUCTURE_TYPE_INSTANCE_CREATE_INFO}; ici.pApplicationInfo = &app; VkInstance instance;
    CHECK(vkCreateInstance(&ici, nullptr, &instance) == VK_SUCCESS);
    uint32_t count = 1; VkPhysicalDevice physical; CHECK(vkEnumeratePhysicalDevices(instance, &count, &physical) >= 0 && count);
    VkPhysicalDeviceProperties props; vkGetPhysicalDeviceProperties(physical, &props); fprintf(stderr, "GPU %s\n", props.deviceName);
    uint32_t qn = 0; vkGetPhysicalDeviceQueueFamilyProperties(physical, &qn, nullptr); std::vector<VkQueueFamilyProperties> fam(qn);
    vkGetPhysicalDeviceQueueFamilyProperties(physical, &qn, fam.data()); unsigned family = 0; while (!(fam.at(family).queueFlags & VK_QUEUE_GRAPHICS_BIT)) ++family;
    float priority = 1; VkDeviceQueueCreateInfo qci{VK_STRUCTURE_TYPE_DEVICE_QUEUE_CREATE_INFO}; qci.queueFamilyIndex = family; qci.queueCount = 1; qci.pQueuePriorities = &priority;
    VkPhysicalDeviceVulkan12Features f12{VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_VULKAN_1_2_FEATURES}; f12.timelineSemaphore = VK_TRUE;
    VkDeviceCreateInfo dci{VK_STRUCTURE_TYPE_DEVICE_CREATE_INFO}; dci.pNext = &f12; dci.queueCreateInfoCount = 1; dci.pQueueCreateInfos = &qci;
    CHECK(vkCreateDevice(physical, &dci, nullptr, &device) == VK_SUCCESS); vkGetDeviceQueue(device, family, 0, &queue);
    VkSemaphoreTypeCreateInfo type{VK_STRUCTURE_TYPE_SEMAPHORE_TYPE_CREATE_INFO}; type.semaphoreType = VK_SEMAPHORE_TYPE_TIMELINE;
    VkSemaphoreCreateInfo sci{VK_STRUCTURE_TYPE_SEMAPHORE_CREATE_INFO}; sci.pNext = &type;
    CHECK(vkCreateSemaphore(device, &sci, nullptr, &timeline) == VK_SUCCESS); CHECK(vkCreateSemaphore(device, &sci, nullptr, &gate) == VK_SUCCESS);
    VkCommandPoolCreateInfo pci{VK_STRUCTURE_TYPE_COMMAND_POOL_CREATE_INFO}; pci.queueFamilyIndex = family;
    CHECK(vkCreateCommandPool(device, &pci, nullptr, &command_pool) == VK_SUCCESS);
    VkDeviceSize limits[VK_MAX_MEMORY_HEAPS]; for (auto& l : limits) l = budget;
    VmaVulkanFunctions fn{}; fn.vkGetInstanceProcAddr = vkGetInstanceProcAddr; fn.vkGetDeviceProcAddr = vkGetDeviceProcAddr;
    fn.vkAllocateMemory = t196_wrap_allocate(vkAllocateMemory); fn.vkFreeMemory = T198::WrapFree(vkFreeMemory);
    VmaAllocatorCreateInfo aci{}; aci.physicalDevice = physical; aci.device = device; aci.instance = instance; aci.vulkanApiVersion = VK_API_VERSION_1_2;
    aci.preferredLargeHeapBlockSize=M2_ENABLED?M2::BlockBytes:0;aci.pHeapSizeLimit = limits; aci.pVulkanFunctions = &fn; aci.pDeviceMemoryCallbacks = &T198::memory_callbacks;
    CHECK(vmaCreateAllocator(&aci, &allocator) == VK_SUCCESS);
}
static u64 Now() { return T249::Now(); }
int main(int argc, char** argv) {
    CHECK(argc == 4);
    CHECK(lift_session_reserve(argv[1], "00000000000000000000000000000249", 1, 2)); t196_init();
    const u64 budget = strtoull(argv[2], nullptr, 0) * MiB; const std::string mode = argv[3];
    Setup(budget);
    Scheduler scheduler; BufferCache cache(scheduler);
    scheduler.PopPendingOperations(); // first draw boundary
    auto& old = cache.Add(1, 0x400000, MiB); auto& keep = cache.Add(2, 0x500000, MiB);
    Fill(old, 0x31); Fill(keep, 0);
    // GPU last use of the retired buffer is in the current, unsubmitted tick.
    Copy(scheduler, old, keep, MiB);
    const u64 retire_tick = scheduler.CurrentTick();
    if (mode == "blocked") scheduler.hold = true;           // GPU cannot pass the gate
    Buffer replacement; VkResult result{}; u64 elapsed = 0; bool nested = false;
    // OOM inside a deferred callback (queued before the retirement): M1 must not wait/pop.
    if (mode == "callback")
        scheduler.DeferOperation([&] { nested = true; const u64 t = Now(); result = Create(&scheduler, replacement, 0x600000, 3 * MiB); elapsed = Now() - t; });
    if (mode == "young") { scheduler.PopPendingOperations(); cache.DeleteBuffer({1}); } // same draw
    else {
        cache.DeleteBuffer({1});
        if (mode == "bound") scheduler.Flush();             // retirement tick already submitted
        scheduler.PopPendingOperations();                   // next draw starts
    }
    if (mode == "bound") T249::OnVertexStateRecorded();
    const unsigned calls0=raw_calls,never0=never_calls,neverfail0=never_failures;
    const u64 returned0 = T198::returned.load(), submits0 = scheduler.submits, cpu0 = scheduler.CurrentTick();
    if (mode == "callback") {
        scheduler.Finish();
        CHECK(nested && T249::attempts.load() == 0);
    } else {
        const u64 t = Now(); result = Create(&scheduler, replacement, 0x600000, 3 * MiB); elapsed = Now() - t;
    }
    const unsigned m1_submits = scheduler.submits - unsigned(submits0);
    const u64 m1_cpu = scheduler.CurrentTick() - cpu0;
    const u64 drained = T198::returned.load() - returned0;
    const bool old_alive = cache.slot_buffers.values.count(1) == 1;
    int contents = -1;
    if (result == VK_SUCCESS) {
        CHECK(!old_alive);
        Copy(scheduler, keep, replacement, MiB); scheduler.Finish();
        contents = Equals(replacement, 0x31, 0, MiB) && Equals(keep, 0x31, 0, MiB);
    } else {
        if (mode == "blocked") { CHECK(old_alive && drained == 0); CHECK(elapsed >= T249_WAIT_NS && elapsed < T249_WAIT_NS + 1'000'000'000ull); }
        if (mode == "young") CHECK(old_alive && drained == 0);
        if (mode == "callback") CHECK(!old_alive); // normal pop after the callback
        scheduler.Release();
        scheduler.PopPendingOperations(); // next draw boundary: young work is now old
        scheduler.Finish(); scheduler.Finish();
        CHECK(cache.slot_buffers.values.count(1) == 0);
        contents = Equals(keep, 0x31, 0, MiB);
    }
    CHECK(vkDeviceWaitIdle(device) == VK_SUCCESS);
    printf("VMA raw_calls=%u never_calls=%u never_failures=%u\n",raw_calls-calls0,never_calls-never0,never_failures-neverfail0);
    printf("RESULT mode=%s enabled=%d budget=%llu result=%d returned=%llu old_alive_after_m1=%d flushes=%u cpu_advanced=%llu elapsed_ns=%llu attempts=%llu recovered=%llu kept_young=%llu contents=%d retire_tick=%llu errors=%llu\n",
           mode.c_str(), T249_OOM_RETRY, (unsigned long long)budget, int(result), (unsigned long long)drained, int(old_alive),
           m1_submits, (unsigned long long)m1_cpu, (unsigned long long)elapsed,
           (unsigned long long)T249::attempts.load(), (unsigned long long)T249::recovered.load(), (unsigned long long)T249::kept_young.load(),
           contents, (unsigned long long)retire_tick, (unsigned long long)T198::tracking_errors.load());
    fflush(stdout);
    // Clean shutdown within the fixture: destroy remaining buffers before the allocator.
    cache.slot_buffers.values.clear();
    if (replacement.handle) { vmaDestroyBuffer(allocator, replacement.handle, replacement.allocation); replacement.handle = VK_NULL_HANDLE; }
    vmaDestroyAllocator(allocator);
    return 0;
}
