"""G4 overlay (partial cut): TryMakeBuffer factory + GC prep-depth guard.

Runs after t8_gc_g3_overlay. buffer.h/buffer.cpp/buffer_cache.cpp/vk_rasterizer.cpp
are already switch-wrapped, so G4 edits only the active branch via _unwrap/_rewrap.
This cut adds:
- TryMakeBuffer: builds a Buffer outside SlotVector::insert and returns VkResult.
- CreateBuffer: constructs via TryMakeBuffer and insert(std::move) after success,
  rolling back only its own is_picked marks on failure. No GC runs inside CreateBuffer.
- A file-local prepare-depth RAII guard in vk_rasterizer.cpp; OnSubmit runs GC only at
  depth zero.
Full OOM injection / backend propagation is the next step and is not wired here.
"""
from pathlib import Path


def _once(text, old, new):
    if text.count(old) != 1:
        raise RuntimeError("G4 anchor count " + str(text.count(old)) + ": " + repr(old[:80]))
    return text.replace(old, new, 1)


def _unwrap(wrapped):
    lines = wrapped.splitlines(keepends=True)
    if_start = next(i for i, l in enumerate(lines) if l.startswith("#if "))
    cond = lines[if_start].rstrip("\n")
    preamble = "".join(lines[:if_start])
    depth = 0
    else_i = endif_i = None
    for i in range(if_start, len(lines)):
        s = lines[i].strip()
        if s.startswith("#if"):
            depth += 1
        elif s == "#else":
            if depth == 1 and else_i is None:
                else_i = i
        elif s == "#endif":
            depth -= 1
            if depth == 0:
                endif_i = i
                break
    assert else_i is not None and endif_i is not None, (else_i, endif_i)
    return preamble, cond, "".join(lines[if_start + 1:else_i]), "".join(lines[else_i + 1:endif_i])


def _rewrap(preamble, cond, branch, original):
    return preamble + cond + "\n" + branch + "#else\n" + original + "#endif\n"


def apply(upstream: Path, root: Path, save, switch):
    def generated(rel):
        base = root / "src" if rel.endswith(".cpp") else root / "include"
        return (base / rel).read_text()

    # --- buffer.h: TryMakeBuffer declaration ---------------------------------
    rel = "video_core/buffer_cache/buffer.h"
    preamble, cond, branch, original = _unwrap(generated(rel))
    old = "class StreamBuffer : public Buffer {"
    new = """/// Builds a Buffer outside SlotVector::insert and publishes it only on VK_SUCCESS.
/// out is reset at entry and left empty on failure.
[[nodiscard]] VkResult TryMakeBuffer(const Vulkan::Instance& instance,
                                     Vulkan::Scheduler& scheduler, MemoryUsage usage,
                                     VAddr cpu_addr, vk::BufferUsageFlags flags,
                                     u64 size_bytes, std::optional<Buffer>& out);

class StreamBuffer : public Buffer {"""
    branch = _once(branch, old, new)
    save(rel, _rewrap(preamble, cond, branch, original))

    # --- buffer.cpp: TryMakeBuffer implementation -----------------------------
    rel = "video_core/buffer_cache/buffer.cpp"
    preamble, cond, branch, original = _unwrap(generated(rel))
    old = "void Buffer::Fill(u64 offset, u32 num_bytes, u32 value) {"
    new = """VkResult TryMakeBuffer(const Vulkan::Instance& instance, Vulkan::Scheduler& scheduler,
                       MemoryUsage usage, VAddr cpu_addr, vk::BufferUsageFlags flags,
                       u64 size_bytes, std::optional<Buffer>& out) {
    out.reset();
    Buffer buffer(instance, scheduler, usage, cpu_addr, flags, size_bytes);
    if (!buffer.Handle()) {
        // UniqueBuffer::Create published nothing on failure and already has
        // buffer_ci_unsafe/alloc_ci/result in scope for t8_oom_report (G3 hook).
        return VK_ERROR_OUT_OF_DEVICE_MEMORY;
    }
    out.emplace(std::move(buffer));
    return VK_SUCCESS;
}

void Buffer::Fill(u64 offset, u32 num_bytes, u32 value) {"""
    branch = _once(branch, old, new)
    save(rel, _rewrap(preamble, cond, branch, original))

    # --- buffer_cache.cpp: CreateBuffer via TryMakeBuffer ---------------------
    rel = "video_core/buffer_cache/buffer_cache.cpp"
    preamble, cond, branch, original = _unwrap(generated(rel))
    old = """    const OverlapResult overlap = ResolveOverlaps(device_addr, wanted_size);
    const u32 size = static_cast<u32>(overlap.end - overlap.begin);
    const BufferId new_buffer_id =
        slot_buffers.insert(instance, scheduler, MemoryUsage::DeviceLocal, overlap.begin,
                            AllFlags | vk::BufferUsageFlagBits::eShaderDeviceAddress, size);
    auto& new_buffer = slot_buffers[new_buffer_id];
    for (const BufferId overlap_id : overlap.ids) {
        JoinOverlap(new_buffer_id, overlap_id, !overlap.has_stream_leap);
    }
    Register(new_buffer_id);
    return new_buffer_id;
}"""
    new = """    const OverlapResult overlap = ResolveOverlaps(device_addr, wanted_size);
    const u32 size = static_cast<u32>(overlap.end - overlap.begin);
    std::optional<Buffer> new_buffer;
    if (TryMakeBuffer(instance, scheduler, MemoryUsage::DeviceLocal, overlap.begin,
                      AllFlags | vk::BufferUsageFlagBits::eShaderDeviceAddress, size,
                      new_buffer) != VK_SUCCESS) {
        // No GC here: resolve -> construct -> insert -> join -> register stays atomic.
        // Roll back only this resolution's is_picked marks. Full backend propagation
        // and the OOM injection harness are the next G4 step.
        LOG_CRITICAL(Render_Vulkan, "Buffer creation failed for {:#x} ({} bytes)", overlap.begin,
                     size);
        for (const BufferId overlap_id : overlap.ids) {
            if (!IsBufferInvalid(overlap_id)) {
                slot_buffers[overlap_id].is_picked = false;
            }
        }
        return BufferId{};
    }
    const BufferId new_buffer_id = slot_buffers.insert(std::move(*new_buffer));
    for (const BufferId overlap_id : overlap.ids) {
        JoinOverlap(new_buffer_id, overlap_id, !overlap.has_stream_leap);
    }
    Register(new_buffer_id);
    return new_buffer_id;
}"""
    branch = _once(branch, old, new)
    save(rel, _rewrap(preamble, cond, branch, original))

    # --- vk_rasterizer.cpp: prepare-depth guard + OnSubmit gate ---------------
    rel = "video_core/renderer_vulkan/vk_rasterizer.cpp"
    preamble, cond, branch, original = _unwrap(generated(rel))
    old = """namespace Vulkan {

static Shader::PushData MakeUserData(const AmdGpu::Regs& regs) {"""
    new = """namespace Vulkan {

namespace {
u32 prepare_depth = 0;

struct ScopedPrepareGuard {
    ScopedPrepareGuard() {
        ++prepare_depth;
    }
    ~ScopedPrepareGuard() {
        --prepare_depth;
    }
    ScopedPrepareGuard(const ScopedPrepareGuard&) = delete;
    ScopedPrepareGuard& operator=(const ScopedPrepareGuard&) = delete;
};
} // namespace

static Shader::PushData MakeUserData(const AmdGpu::Regs& regs) {"""
    branch = _once(branch, old, new)

    for sig in (
        "void Rasterizer::Draw(bool is_indexed, u32 index_offset) {",
        "void Rasterizer::DrawIndirect(bool is_indexed, VAddr arg_address, u32 offset, u32 stride,\n"
        "                              u32 max_count, VAddr count_address) {",
        "void Rasterizer::DispatchDirect() {",
        "void Rasterizer::DispatchIndirect(VAddr address, u32 offset, u32 size) {",
    ):
        old = sig + "\n    RENDERER_TRACE;"
        new = sig + "\n    RENDERER_TRACE;\n    ScopedPrepareGuard prepare_guard;"
        branch = _once(branch, old, new)

    old = """    texture_cache.ProcessDownloadImages();
    texture_cache.RunGarbageCollector();
    buffer_cache.RunGarbageCollector();
}"""
    new = """    texture_cache.ProcessDownloadImages();
    if (prepare_depth == 0) {
        texture_cache.RunGarbageCollector();
        buffer_cache.RunGarbageCollector();
    } else {
        LOG_WARNING(Render_Vulkan, "GC skipped: prepare depth {} != 0", prepare_depth);
    }
}"""
    branch = _once(branch, old, new)
    save(rel, _rewrap(preamble, cond, branch, original))
