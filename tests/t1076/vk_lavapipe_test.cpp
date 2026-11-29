#ifdef T1172_CAPTURE_LAVAPIPE
#include "../t1172_capture/lavapipe.cpp"
#else
// T1076 integration test of the Vulkan glue (t1076_vk.h) on a real Vulkan implementation
// (lavapipe). Checks API legality of the marker sequence, CPU visibility of the confirmed
// word after completion, the unsubmitted (in-flight) window report and the disarmed path.
// Build: see tests/t1076/run_host.sh
#define VULKAN_HPP_DISPATCH_LOADER_DYNAMIC 1
#include <vulkan/vulkan.hpp>
VULKAN_HPP_DEFAULT_DISPATCH_LOADER_DYNAMIC_STORAGE

#include "t1076_vk.h"
#include "t1141_wait.h"

#include <cstdlib>
#include <string>
#include <vector>

static int g_fail;
#define CHECK(c)                                                                     \
    do {                                                                             \
        if (!(c)) {                                                                  \
            std::fprintf(stderr, "FAIL line %d: %s\n", __LINE__, #c);                \
            ++g_fail;                                                                \
        }                                                                            \
    } while (0)

static std::string DumpText() {
    std::string s;
    T1076::Dump(T1076::g_ring, [&](const char* t, int n) { s.append(t, size_t(n)); });
    return s;
}

int main(int argc, char** argv) {
    const bool expect_optin = argc > 1 && std::string(argv[1]) == "on";
    vk::DynamicLoader loader;
    VULKAN_HPP_DEFAULT_DISPATCHER.init(loader.getProcAddress<PFN_vkGetInstanceProcAddr>("vkGetInstanceProcAddr"));
    vk::ApplicationInfo app{"t1076", 1, "t1076", 1, VK_API_VERSION_1_3};
    vk::Instance inst = vk::createInstance(vk::InstanceCreateInfo{{}, &app});
    VULKAN_HPP_DEFAULT_DISPATCHER.init(inst);
    vk::PhysicalDevice phys;
    for (auto p : inst.enumeratePhysicalDevices()) {
        if (std::string(p.getProperties().deviceName.data()).find("llvmpipe") != std::string::npos) phys = p;
    }
    if (!phys) { std::puts("SKIP no llvmpipe/lavapipe"); return 0; }
    uint32_t qf = 0;
    auto fams = phys.getQueueFamilyProperties();
    for (uint32_t i = 0; i < fams.size(); ++i)
        if (fams[i].queueFlags & vk::QueueFlagBits::eCompute) { qf = i; break; }
    float prio = 1.f;
    vk::DeviceQueueCreateInfo qci{{}, qf, 1, &prio};
    vk::PhysicalDeviceVulkan13Features f13{};
    f13.synchronization2 = VK_TRUE;
    vk::DeviceCreateInfo dci{{}, qci};
    vk::PhysicalDeviceTimelineSemaphoreFeatures timeline_feature{};
    timeline_feature.timelineSemaphore = VK_TRUE;
    f13.pNext = &timeline_feature;
    dci.pNext = &f13;
    vk::Device dev = phys.createDevice(dci);
    VULKAN_HPP_DEFAULT_DISPATCHER.init(dev);
    vk::Queue queue = dev.getQueue(qf, 0);

    // minimal compute pipeline (empty main)
    const uint32_t spv[] = {0x07230203, 0x00010000, 0, 5, 0,
                            0x00020011, 1, 0x0003000e, 0, 1, 0x0005000f, 5, 3, 0x6e69616d, 0,
                            0x00060010, 3, 17, 1, 1, 1, 0x00020013, 1, 0x00030021, 2, 1,
                            0x00050036, 1, 3, 0, 2, 0x000200f8, 4, 0x000100fd, 0x00010038};
    vk::ShaderModule sm = dev.createShaderModule(vk::ShaderModuleCreateInfo{{}, sizeof spv, spv});
    vk::PipelineLayout pl = dev.createPipelineLayout({});
    vk::ComputePipelineCreateInfo pci{};
    pci.stage = vk::PipelineShaderStageCreateInfo{{}, vk::ShaderStageFlagBits::eCompute, sm, "main"};
    pci.layout = pl;
    vk::Pipeline pipe = dev.createComputePipeline({}, pci).value;
    vk::CommandPool pool = dev.createCommandPool({{}, qf});

    const int sched_a = 0, sched_b = 0;  // distinct addresses stand in for schedulers
    const bool claimed = T1076::Claim(&sched_a, dev, phys, uint64_t(reinterpret_cast<uintptr_t>(VkQueue(queue))));
    CHECK(claimed == expect_optin);
    if (!expect_optin) {
        CHECK(T1076::state.load() == 2);
        CHECK(!T1076::g_ring.armed.load());
        CHECK(DumpText().find("T1076_STATE armed=0 optin=0") != std::string::npos);
        std::puts("T1076 vulkan test PASS (disarmed path)");
        return g_fail ? 1 : 0;
    }
    CHECK(T1076::g_ring.armed.load());
    CHECK(T1076::g_ring.attach_rc.load() == 0);
    CHECK(!T1076::Claim(&sched_b, dev, phys, 0));  // another scheduler never writes the ring
    CHECK(T1076::g_ring.foreign.load() == 1);

    // 1. record 50 ops (dispatch + marker), unsubmitted: window must cover all, nothing confirmed
    vk::CommandBuffer cmd = dev.allocateCommandBuffers({pool, vk::CommandBufferLevel::ePrimary, 1})[0];
    cmd.begin(vk::CommandBufferBeginInfo{});
    cmd.bindPipeline(vk::PipelineBindPoint::eCompute, pipe);
    for (uint32_t i = 1; i <= 50; ++i) {
        cmd.dispatch(i, 1, 1);
        T1076::Op op{};
        op.kind = T1076::KindDispatch; op.dim[0] = i; op.dim[1] = 1; op.dim[2] = 1; op.cs = 0x932923548f1ull; op.submit = 7;
        op.queue = T1076::queue_handle; op.nres = 1; op.res[0] = {0x1234, 0x40000000ull + i, 256};
        uint32_t seq = 0;
        CHECK(T1076::g_ring.Record(op, T1076::NowNs(), seq));
        CHECK(seq == i);
        T1076::EmitMarker(VkCommandBuffer(cmd), seq);
    }
    cmd.end();
    std::string d = DumpText();
    CHECK(d.find("marker_valid=1") != std::string::npos);
    CHECK(d.find("T1076_CONFIRMED none=1") != std::string::npos);
    CHECK(d.find("in_flight=50") != std::string::npos);
    CHECK(d.find("role=window id=1:50 status=ok") != std::string::npos);

    // 2. submit and wait: the host-coherent marker must read 50 without any extra invalidate
    vk::CommandBuffer raw = cmd;
    vk::SubmitInfo si{};
    si.commandBufferCount = 1;
    si.pCommandBuffers = &raw;
    queue.submit(si);
    queue.waitIdle();
    CHECK(T1076::g_ring.Confirmed() == 50);
    d = DumpText();
    CHECK(d.find("role=confirmed id=1:50 status=ok kind=dispatch") != std::string::npos);
    CHECK(d.find("dim=50,1,1") != std::string::npos);
    CHECK(d.find("in_flight=0") != std::string::npos);
    CHECK(d.find("res=1234:40000032+100") != std::string::npos);

    // 3. second batch continues the same generation
    vk::CommandBuffer cmd2 = dev.allocateCommandBuffers({pool, vk::CommandBufferLevel::ePrimary, 1})[0];
    cmd2.begin(vk::CommandBufferBeginInfo{});
    cmd2.bindPipeline(vk::PipelineBindPoint::eCompute, pipe);
    for (uint32_t i = 51; i <= 60; ++i) {
        cmd2.dispatch(1, 1, 1);
        T1076::Op op{};
        op.kind = T1076::KindDispatch;
        uint32_t seq = 0;
        CHECK(T1076::g_ring.Record(op, T1076::NowNs(), seq) && seq == i);
        T1076::EmitMarker(VkCommandBuffer(cmd2), seq);
    }
    cmd2.end();
    raw = cmd2;
    queue.submit(si);
    queue.waitIdle();
    CHECK(T1076::g_ring.Confirmed() == 60);

    vk::SemaphoreTypeCreateInfo type{vk::SemaphoreType::eTimeline,0};
    vk::SemaphoreCreateInfo sci{};
    sci.pNext = &type;
    auto timeline = dev.createSemaphore(sci);
    const uint32_t id = T1141::Next();
    std::string journal;
    for (unsigned phase = 1; phase <= 3; ++phase) {
        auto cb = dev.allocateCommandBuffers({pool, vk::CommandBufferLevel::ePrimary, 1})[0];
        cb.begin(vk::CommandBufferBeginInfo{});
        if (phase == T1141::Preparation) {
            T1076::EmitMarker(VkCommandBuffer(cb),61); // actual transfer in preparation
        } else if (phase == T1141::Dispatch) {
            CHECK(journal.find("phase=preparation event=returned tick=2 result_available=1 result=0") != journal.npos);
            cb.bindPipeline(vk::PipelineBindPoint::eCompute, pipe);
            cb.dispatch(4,1,1);
        }
        cb.end();
        const uint64_t tick = phase;
        T1141::Drain(id,T1141::Phase(phase),
            [&](const char* data,size_t n) { journal.append(data,n); return true; },
            [&] {
                vk::TimelineSemaphoreSubmitInfo value{};
                value.setSignalSemaphoreValues(tick);
                vk::SubmitInfo submit{};
                submit.pNext = &value;
                submit.setCommandBuffers(cb).setSignalSemaphores(timeline);
                queue.submit(submit);
                return tick;
            },
            [&](uint64_t target) {
                vk::SemaphoreWaitInfo wait{};
                wait.setSemaphores(timeline).setValues(target);
                return int(dev.waitSemaphores(&wait,UINT64_MAX));
            }, [](const char*,int32_t) { std::abort(); });
    }
    CHECK(T1141::durable_success.load() == 7);
    dev.destroySemaphore(timeline);

    dev.destroy();
    inst.destroy();
    if (g_fail) { std::fprintf(stderr, "T1076 vulkan test: %d failure(s)\n", g_fail); return 1; }
    std::puts("T1076 vulkan test PASS (armed path)");
    return 0;
}

#endif
