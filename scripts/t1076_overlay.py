"""T1076: breadcrumb ring overlay over the sealed NRO 89 renderer tree.

generate(tree, repo) patches an already copied 89 tree in place. Every edit asserts the
exact number of matches so an unexpected base fails loudly instead of silently skipping.
Nothing here changes behaviour unless the enable file exists at the first marked
operation; the ring itself only adds barriers + a 4 byte fill after marked operations.
"""
import re
import shutil
from pathlib import Path


def sub1(text, old, new, count=1):
    n = text.count(old)
    assert n == count, 'expected %d match(es), found %d for %r' % (count, n, old[:80])
    return text.replace(old, new)


def regex_sub(text, pattern, repl, count):
    out, n = re.subn(pattern, repl, text, flags=re.M)
    assert n == count, 'expected %d regex match(es), found %d for %r' % (count, n, pattern[:80])
    return out


SCHEDULER_BLOCK = r'''
// ---- T1076 breadcrumb ring (opt-in, see t1076_breadcrumbs.h / t1076_vk.h) ----
namespace {
struct T1076Pass { uint32_t draws{}; uint64_t hash{}; unsigned nres{}; T1076::Res res[T1076::MaxRes]{}; };
T1076Pass t1076_pass;
bool T1076Claim(Scheduler& s) {
    const int st = T1076::state.load(std::memory_order_acquire);
    if (st == 2) return false;
    if (st == 1) {
        if (T1076::owner != &s) { T1076::g_ring.foreign.fetch_add(1, std::memory_order_relaxed); return false; }
        return true;
    }
    VkDevice dev{}; VkPhysicalDevice phys{}; uint64_t queue{};
    {
        std::lock_guard lock(timestamp_mutex);
        auto it = timestamp_rings.find(&s);
        if (it == timestamp_rings.end()) return false;
        dev = it->second.device; phys = it->second.physical; queue = it->second.progress_queue;
    }
    return T1076::Claim(&s, dev, phys, queue);
}
void T1076Collect(T1076::Res* out, unsigned& nres, const void* infos, unsigned n) {
    auto* b = static_cast<const VkDescriptorBufferInfo*>(infos);
    nres = n < T1076::MaxRes ? n : T1076::MaxRes;
    for (unsigned i = 0; i < nres; ++i) out[i] = {reinterpret_cast<uint64_t>(b[i].buffer), b[i].offset, b[i].range};
}
void T1076Emit(Scheduler& s, T1076::Op& op) {
    op.submit = s.CurrentTick();
    op.queue = T1076::queue_handle;
    std::lock_guard lock(T1076::mu);
    uint32_t seq = 0;
    if (T1076::g_ring.Record(op, T1076::NowNs(), seq)) T1076::EmitMarker(static_cast<VkCommandBuffer>(s.CommandBuffer()), seq);
}
} // namespace

bool T1125Enabled(Scheduler& s) {
    if (!T1076Claim(s)) return false;
    static const bool enabled = [] {
        struct stat st{};
        const bool found = ::stat("sdmc:/switch/me1-dispatch-isolate.enable", &st) == 0;
        if (lift_overlay_log) lift_overlay_log("T1125_ISOLATION enabled=%u", unsigned(found));
        return found;
    }();
    return enabled;
}

void T1076Op(Scheduler& s, uint32_t kind, uint64_t cs, const uint32_t* dim, const void* infos, unsigned n, const uint32_t* ud, const uint8_t* offsets) {
    if (!T1076Claim(s)) return;
    T1076::Op op{};
    op.kind = kind; op.cs = cs;
    if (cs == T1125::Target && ud && offsets) {
        op.ud0 = ud[0];
        std::memcpy(op.offsets, offsets, sizeof(op.offsets));
    }
    if (dim) { op.dim[0] = dim[0]; op.dim[1] = dim[1]; op.dim[2] = dim[2]; }
    if (infos) T1076Collect(op.res, op.nres, infos, n);
    T1076Emit(s, op);
}
void T1076Draw(Scheduler& s, uint64_t hash, const void* infos, unsigned n) {
    if (!T1076Claim(s)) return;
    std::lock_guard lock(T1076::mu);
    if (!t1076_pass.draws) t1076_pass.hash = hash; else if (t1076_pass.hash != hash) t1076_pass.hash = 0;
    ++t1076_pass.draws;
    if (infos) T1076Collect(t1076_pass.res, t1076_pass.nres, infos, n); else t1076_pass.nres = 0;
}
void T1076RenderEnd(Scheduler& s) {
    if (!T1076Claim(s)) return;
    T1076::Op op{};
    {
        std::lock_guard lock(T1076::mu);
        if (!t1076_pass.draws) return;
        op.kind = T1076::KindRenderPass; op.draws = t1076_pass.draws; op.gfx = t1076_pass.hash; op.nres = t1076_pass.nres;
        for (unsigned i = 0; i < op.nres; ++i) op.res[i] = t1076_pass.res[i];
        t1076_pass = T1076Pass{};
    }
    T1076Emit(s, op);
}
'''


def patch_scheduler(path):
    full = path.read_text()
    split = full.index('\n#else\n')  # first half = Switch build; second half = host copy
    t, tail = full[:split], full[split:]
    t = sub1(t, '#include "t577_progress.h"\n', '#include "t577_progress.h"\n#include "t1076_vk.h"\n')
    t = sub1(t, '    T577::Window* progress{};\n', '    T577::Window* progress{};\n    VkPhysicalDevice physical{};\n')
    t = sub1(t, '    ring.device = static_cast<VkDevice>(instance.GetDevice());\n',
             '    ring.device = static_cast<VkDevice>(instance.GetDevice());\n    ring.physical = static_cast<VkPhysicalDevice>(instance.GetPhysicalDevice());\n')
    anchor = '\nScheduler::Scheduler(const Instance& instance)\n'
    t = sub1(t, anchor, SCHEDULER_BLOCK + anchor)
    t = sub1(t, '    T577RenderEnd(*this);\n', '    T577RenderEnd(*this);\n    T1076RenderEnd(*this);\n')
    path.write_text(t + tail)


def patch_rasterizer(path):
    full = path.read_text()
    split = full.index('\n#else\n')  # Switch half only; the host half keeps its own scheduler
    t, tail = full[:split], full[split:]
    t = sub1(t, 'namespace Vulkan { class Scheduler; void T577Mark(Scheduler&, uint64_t, uint64_t); void T577Draw(Scheduler&,uint64_t); }',
             'namespace Vulkan { class Scheduler; void T577Mark(Scheduler&, uint64_t, uint64_t); void T577Draw(Scheduler&,uint64_t); '
             'void T1076Op(Scheduler&, uint32_t, uint64_t, const uint32_t*, const void*, unsigned, const uint32_t*, const uint8_t*); '
             'void T1076Draw(Scheduler&, uint64_t, const void*, unsigned); }')
    # The file holds a Switch half and a host half; only the Switch half is patched.
    disp = ('    cmdbuf.dispatch(cs_program.dim_x, cs_program.dim_y, cs_program.dim_z);\n'
            '    if (T487::Active()) T487::EndCompute(scheduler);\n'
            '    T577Mark(scheduler,0,pipeline->GetStage(Shader::LogicalStage::Compute).pgm_hash);\n')
    marker = ('    auto mark_dispatch = [&](uint32_t kind) {\n'
              '        const uint32_t dim[] = {cs_program.dim_x, cs_program.dim_y, cs_program.dim_z};\n'
              '        T1076Op(scheduler, kind, cs.pgm_hash, dim, buffer_infos.data(), unsigned(buffer_infos.size()), '
              'push_data.ud_regs.data(), push_data.buf_offsets.data());\n    };\n')
    issue, after = disp.split('    if (T487::Active())', 1)
    t = sub1(t, disp, marker + issue +
             '    if (isolate) mark_dispatch(1); // before optional post-dispatch instrumentation\n' +
             '    if (T487::Active())' + after + '    if (!isolate) mark_dispatch(1);\n')
    ind = ('    cmdbuf.dispatchIndirect(buffer->Handle(), base);\n'
           '    if (T487::Active()) T487::EndCompute(scheduler);\n'
           '    T577Mark(scheduler,0,pipeline->GetStage(Shader::LogicalStage::Compute).pgm_hash);\n')
    t = sub1(t, ind, ind + '    { const uint32_t d1076[3] = {uint32_t(size), uint32_t(base), 0}; '
                           'T1076Op(scheduler, 2, pipeline->GetStage(Shader::LogicalStage::Compute).pgm_hash, d1076, buffer_infos.data(), unsigned(buffer_infos.size()), nullptr, nullptr); }\n')
    t = regex_sub(t, r'^(\s*)T577Draw\(scheduler,(.*)\);$',
                  r'\1{ const uint64_t h1076 = \2; T577Draw(scheduler,h1076); T1076Draw(scheduler,h1076,buffer_infos.data(),unsigned(buffer_infos.size())); }', 3)
    t = '#include "t1132_persist.h"\n#include "lift_session.h"\n' + t
    t = t.replace('void T1076Draw(Scheduler&,', 'bool T1125Enabled(Scheduler&); void T1076Draw(Scheduler&,', 1)
    start = t.index('    if (!BindResources(pipeline))', t.index('void Rasterizer::DispatchDirect()'))
    end = t.index('    ResetBindings();', start) + len('    ResetBindings();')
    body = t[start:end]
    assert body.count('cmdbuf.dispatch(') == 1 and body.count('T1076Op(') == 1
    body = sub1(body, '    scheduler.EndRendering();', """    scheduler.EndRendering();
    if (isolate) {
        // Only the permanent imported arena can carry descriptor slices over a submit.
        if (buffer_infos.size() != 3 || set_writes.size() != 3 || !image_infos.empty() ||
            !T351::imported.buffer || !std::all_of(buffer_infos.begin(), buffer_infos.end(),
                [](const auto& b) { return b.buffer == vk::Buffer{T351::imported.buffer}; })) {
            t33_fatal("T1141 unexpected resources", -1);
            std::abort();
        }
        if (!buffer_barriers.empty()) {
            const vk::DependencyInfo deps{
                .dependencyFlags = vk::DependencyFlagBits::eByRegion,
                .bufferMemoryBarrierCount = u32(buffer_barriers.size()),
                .pBufferMemoryBarriers = buffer_barriers.data(),
            };
            scheduler.CommandBuffer().pipelineBarrier2(deps);
            buffer_barriers.clear();
        }
        drain(T1141::Preparation);
    }""")
    t = t[:start] + """    const bool isolate = cs.pgm_hash == T1125::Target && T1125Enabled(scheduler);
    const uint32_t id = isolate ? T1141::Next() : 0;
    auto drain = [&](T1141::Phase phase) {
        T1141::Drain(id, phase, lift_session_fatal_write, [&] {
            SubmitInfo info{};
            scheduler.Flush(info);
            return info.signal_ticks[0]; // scheduler appends its timeline to this empty submit
        }, [&](uint64_t tick) {
            return int32_t(T1141WaitTimeline(instance.GetDevice(), scheduler.GetMasterSemaphore()->Handle(),
                                             tick, UINT64_MAX));
        }, [&](const char* op, int32_t rc) {
            if (rc == int32_t(vk::Result::eErrorDeviceLost))
                T514::DeviceLost(instance.GetDevice(), instance.GetGraphicsQueue(), "isolated wait");
            t33_fatal(op, rc);
        });
    };
    if (isolate) drain(T1141::Previous);
""" + body + '\n    if (isolate) drain(T1141::Dispatch);' + t[end:]
    t = sub1(t, '#include "video_core/renderer_vulkan/vk_rasterizer.h"',
             '#include "video_core/renderer_vulkan/vk_rasterizer.h"\n#include "t351_host_import.h"\n'
             '#include "t514_device_fault.h"\n#include "t1141_wait.h"\n'
             'extern "C" void t33_fatal(const char*, int32_t);\n'
             'namespace Vulkan { vk::Result T1141WaitTimeline(vk::Device,vk::Semaphore,u64,u64); }')
    path.write_text(t + tail)


def patch_diag(path):
    t = path.read_text()
    assert '#include "t577_progress.h"' in t, 't577 include anchor missing in t8_oom_diag.cpp'
    t = sub1(t, '#include "t577_progress.h"', '#include "t577_progress.h"\n#include "t1076_breadcrumbs.h"')
    old = ' for(const auto& w:T577::windows) if(w.initialized.load(std::memory_order_acquire)) w.Dump(['
    i = t.index(old)
    j = t.index('\n', i)
    line_end = j
    t = t[:line_end] + '\n T1076::Dump(T1076::g_ring,[&](const char* text,int n){if(n>0 && used+size_t(n)<=sizeof batch){memcpy(batch+used,text,n);used+=n;}});' + t[line_end:]
    t = sub1(t, '#include "t1076_breadcrumbs.h"', '#include "t1076_breadcrumbs.h"\n#include "t1125_dispatch.h"')
    t = sub1(t, '#include "t1125_dispatch.h"', '#include "t1132_persist.h"')
    t = sub1(t, 'static char batch[65536]', 'constexpr size_t batch_capacity = 65536 + T1076::WindowRows * 704; '
             'static char storage[T1132::HeaderSpace + batch_capacity]; char* batch = storage + T1132::HeaderSpace')
    t = sub1(t, 'sizeof batch', 'batch_capacity', 3)
    t = sub1(t, '(void)lift_session_fatal_write(batch,(unsigned long)used);',
             '(void)T1132::Flush(storage, used, lift_session_fatal_write);')
    anchor = ' T1076::Dump(T1076::g_ring,'
    t = sub1(t, anchor, ' const auto progress1125 = T1125::progress.load(std::memory_order_acquire);\n'
             ' emit(snprintf(line,sizeof line,"T1125_ISOLATION ordinal=%llu phase=%s cs=d0b46c74\\n",'
             '(unsigned long long)(progress1125 >> 2), T1125::Name(progress1125)));\n' + anchor)
    t = sub1(t, '#include "t1132_persist.h"', '#include "t1132_persist.h"\n#include "t1141_wait.h"')
    start = t.index(' const auto progress1125')
    end = t.index(' T1076::Dump', start)
    t = t[:start] + t[end:]
    anchor = ' T1076::Dump(T1076::g_ring,'
    i = t.index(anchor)
    j = t.index('\n', i)
    t = t[:i] + r''' const auto last = T1141::last_result.load(std::memory_order_acquire);
 const auto ok = T1141::durable_success.load(std::memory_order_acquire);
 emit(snprintf(line,sizeof line,"T1141_CPU_SNAPSHOT returned_key=%llu result=%d durable_success_key=%llu\n",
      (unsigned long long)(last>>32), int32_t(last), (unsigned long long)ok));
 const auto& ring=T1076::g_ring;
 if (ring.armed.load(std::memory_order_acquire) && ring.marker) {
   const auto latest=ring.latest.load(std::memory_order_acquire);
   emit(snprintf(line,sizeof line,"T1141_GPU_HINT raw=%u magic=%u generation=%u latest_recorded=%u dropped=%llu\n",
        ring.Confirmed(),ring.marker->magic,ring.marker->gen,latest,(unsigned long long)ring.dropped.load()));
   // Choose the CPU-recorded tail independently of all mapped GPU words.
   const auto count=std::min<uint32_t>(T1076::WindowRows,latest-ring.first);
   for (uint32_t i=0;i<count;++i)
     emit(T1076::FormatRow(line,sizeof line,"recorded",ring,latest-count+1+i));
 }''' + t[j:]
    path.write_text(t)


def generate(tree, repo):
    tree = Path(tree)
    repo = Path(repo)
    d = repo / 'renderer/switch_videocore/diagnostics'
    shutil.copy2(d / 't1076_breadcrumbs.h', tree / 't1076_breadcrumbs.h')
    shutil.copy2(d / 't1132_persist.h', tree / 't1132_persist.h')
    shutil.copy2(d / 't1125_dispatch.h', tree / 't1125_dispatch.h')
    shutil.copy2(d / 't1076_vk.h', tree / 't1076_vk.h')
    patch_scheduler(tree / 'video_core/renderer_vulkan/vk_scheduler.cpp')
    patch_rasterizer(tree / 'video_core/renderer_vulkan/vk_rasterizer.cpp')
    patch_diag(tree / 't8_oom_diag.cpp')

    shutil.copy2(d / 't1141_wait.h', tree / 't1141_wait.h')
    path = tree / 'video_core/renderer_vulkan/vk_master_semaphore.cpp'
    t = path.read_text()
    a = t.index('    const vk::SemaphoreWaitInfo wait_info')
    b = t.index('    T63::Result', a)
    low_level = t[a:b].replace('&semaphore.get()', '&sem').replace(
        'const auto result=instance.GetDevice().waitSemaphores', 'return device.waitSemaphores')
    t = t[:a] + '    const auto result=T1141WaitTimeline(instance.GetDevice(), *semaphore, tick, timeout_ns);\n' + t[b:]
    anchor = 'vk::Result MasterSemaphore::Wait(u64 tick, u64 timeout_ns)'
    t = sub1(t, anchor, 'vk::Result T1141WaitTimeline(vk::Device device, vk::Semaphore sem, u64 tick, u64 timeout_ns) {\n'
             + low_level + '}\n\n' + anchor)
    path.write_text(t)
