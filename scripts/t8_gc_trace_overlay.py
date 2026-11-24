"""5b trace producers overlay (E3): emit GC trace events through the b818f2bf sink.

Runs after t8_gc_preventive_overlay. buffer.h and buffer_cache.cpp are already
switch-wrapped, so this overlay edits only the active branch via _unwrap/_rewrap.

All instrumentation is gated by T8_GC_PREVENTIVE (the NRO 10 cut): the producers
compile to nothing in non-preventive builds. The sink b818f2bf owns the envelope
and durability; here E3 owns kind IDs, fixed little-endian payloads and the submit
semantics (submit = gc_tick, one unit per OnSubmit; tick_ns passed as 0).

Events (kind, payload struct):
  2 BUFFER_CREATE   id, gen, guest_addr, size, usage, dedicated, reserved
  3 BUFFER_DESTROY  id, gen, cause(0=GC,1=join,2=other), size   (physical VMA release)
  4 LRU_UPDATE      id, gen, lru_tick   (after every Touch, including first use)
  5 JOIN_OVERLAP    new_id, new_gen, overlap_id, overlap_gen, new_addr, new_size,
                    overlap_size   (logical absorption; VMA release is BUFFER_DESTROY)
  6 GC_BEGIN        gc_id, flags(bit0 force,bit1 aggressive), total_used, min, critical,
                    ticks_to_destroy, max_deletions, scan_limit
  7 CANDIDATE_STATE gc_id, id, gen, lru_tick, exclusions (6 bits)   (before decision)
  8 GC_DECISION     gc_id, id, gen, decision(0 omit,1 evict), reason, bytes
  9 GC_END          gc_id, candidates, stop_reason, evicted_count, evicted_bytes,
                    omitted_count, omitted_bytes
 10 DMA_MARK        id, gen

Logical absorption (JOIN_OVERLAP) and physical release (BUFFER_DESTROY) are split:
DeleteBuffer defers slot_buffers.erase to the scheduler, so the VMA allocation stays
alive after the join/eviction decision. The reader adds live bytes on BUFFER_CREATE
and subtracts only on BUFFER_DESTROY, never on JOIN_OVERLAP (no double count).
"""
from pathlib import Path


def _once(text, old, new):
    if text.count(old) != 1:
        raise RuntimeError("trace anchor count " + str(text.count(old)) + ": " + repr(old[:120]))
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


HELPERS = """#ifdef T8_GC_PREVENTIVE
// ---- 5b trace producers (E3) ------------------------------------------------
// Sink b818f2bf owns the envelope/durability; here E3 owns kind IDs, fixed
// little-endian payloads and the submit semantics (submit = gc_tick, tick_ns = 0).
namespace {
u64 t8_trace_next_gen = 0;
u64 t8_trace_next_gc = 0;
std::atomic_flag t8_submit_lock = ATOMIC_FLAG_INIT;
LiftGcSubmitSample t8_submit_latest{};
bool t8_submit_valid = false;
u64 t8_dma_marked_count = 0, t8_dma_marked_bytes = 0;
LiftGcSubmitSample t8_submit_work{}; // CP-owned, never accessed by sampler


enum : u32 {
    T8_KIND_BUF_CREATE = 2,
    T8_KIND_BUF_DESTROY = 3,
    T8_KIND_LRU_UPDATE = 4,
    T8_KIND_JOIN = 5,
    T8_KIND_GC_BEGIN = 6,
    T8_KIND_CANDIDATE = 7,
    T8_KIND_GC_DECISION = 8,
    T8_KIND_GC_END = 9,
    T8_KIND_DMA_MARK = 10,
};

#pragma pack(push, 1)
struct T8EvtBufCreate { u32 id; u64 gen; u64 guest_addr; u32 size; u16 usage; u8 dedicated; u8 reserved; };
struct T8EvtBufDestroy { u32 id; u64 gen; u8 cause; u8 reserved[3]; u32 size; };
struct T8EvtLruUpdate { u32 id; u64 gen; u64 lru_tick; };
struct T8EvtJoin { u32 new_id; u64 new_gen; u32 overlap_id; u64 overlap_gen; u64 new_addr; u32 new_size; u32 overlap_size; };
struct T8EvtGcBegin { u32 gc_id; u32 flags; u64 total_used_memory; u64 min_gc_memory; u64 critical_gc_memory; u64 ticks_to_destroy; u32 max_deletions; u32 scan_limit; };
struct T8EvtCandidate { u32 gc_id; u32 id; u64 gen; u64 lru_tick; u8 exclusions; u8 reserved[3]; };
struct T8EvtGcDecision { u32 gc_id; u32 id; u64 gen; u8 decision; u8 reason; u16 reserved; u32 bytes; };
struct T8EvtGcEnd { u32 gc_id; u32 candidates; u8 stop_reason; u8 reserved[3]; u32 evicted_count; u64 evicted_bytes; u32 omitted_count; u64 omitted_bytes; };
struct T8EvtDmaMark { u32 id; u64 gen; };
#pragma pack(pop)

template <typename Payload>
inline void T8TraceEmit(u32 kind, u64 submit, const Payload& p) {
    (void)lift_session_trace_emit(kind, submit, 0, &p, sizeof(p));
}
}  // namespace
extern "C" int lift_vc_gc_submit_snapshot(LiftGcSubmitSample *out) {
    if (!out) return 0;
    if (t8_submit_lock.test_and_set(std::memory_order_acquire)) return -2;
    const bool valid = t8_submit_valid;
    if (valid) *out = t8_submit_latest;
    t8_submit_lock.clear(std::memory_order_release);
    return valid ? 1 : 0;
}
#endif

"""


def apply(upstream: Path, root: Path, save, switch):
    import shutil
    project = Path(__file__).resolve().parents[1]
    for name in ["lift_gc_submit.h"]:
        shutil.copy2(project / "runtime/switch/source" / name, root / "include" / name)
    shutil.copy2(project / "renderer/switch_videocore/include/t8_gc_request.h", root / "include/t8_gc_request.h")

    def generated(rel):
        base = root / "src" if rel.endswith(".cpp") else root / "include"
        return (base / rel).read_text()

    # --- buffer.h: trace identity/lifetime fields ------------------------------
    rel = "video_core/buffer_cache/buffer.h"
    preamble, cond, branch, original = _unwrap(generated(rel))
    old = ("    bool is_picked{};\n    bool is_coherent{};\n    bool is_deleted{};\n"
           "    bool dma_exposed{};\n")
    new = ("    bool is_picked{};\n    bool is_coherent{};\n    bool is_deleted{};\n"
           "    bool dma_exposed{};\n"
           "    u32 trace_id{};\n"
           "    u64 trace_gen{};\n"
           "    u64 trace_lru_tick{};\n"
           "    u8 trace_destroy_cause{2};\n")
    branch = _once(branch, old, new)
    save(rel, _rewrap(preamble, cond, branch, original))

    rel = "video_core/buffer_cache/buffer_cache.cpp"
    preamble, cond, branch, original = _unwrap(generated(rel))

    # --- include the sink header (file scope, so extern "C" resolves globally) --
    old = '#include "video_core/texture_cache/texture_cache.h"\n'
    new = ('#include "video_core/texture_cache/texture_cache.h"\n'
           '#ifdef T8_GC_PREVENTIVE\n#include "lift_trace_sink.h"\n#include "lift_gc_submit.h"\n#include "t8_gc_request.h"\n#include <atomic>\n#endif\n')
    branch = _once(branch, old, new)

    # --- helper block (payload structs, kinds, emit helper, counters) ----------
    old = "namespace VideoCore {\n\nstatic constexpr size_t DataShareBufferSize = 64_KB;\n"
    new = "namespace VideoCore {\n\n" + HELPERS + "static constexpr size_t DataShareBufferSize = 64_KB;\n"
    branch = _once(branch, old, new)

    old = """BufferId BufferCache::CreateBuffer(VAddr device_addr, u32 wanted_size) {
    const VAddr device_addr_end"""
    new = """BufferId BufferCache::CreateBuffer(VAddr device_addr, u32 wanted_size) {
#ifdef T8_GC_PREVENTIVE
    const VAddr t8_original_address = device_addr;
    const u32 t8_original_size = wanted_size;
#endif
    const VAddr device_addr_end"""
    branch = _once(branch, old, new)

    # Pre-allocation context: source identities exist before replacement/VMA.
    old = """    std::optional<Buffer> new_buffer;
    if (TryMakeBuffer"""
    new = """#ifdef T8_GC_PREVENTIVE
    auto t8_source = [&](u32 i) {
        const BufferId id = overlap.ids[i];
        const Buffer& b = slot_buffers[id];
        return T8::GcTrace::Source{0, i, id.index, b.trace_gen, b.CpuAddr(), b.SizeBytes()};
    };
    T8::GcTrace::Scope t8_request(gc_tick, t8_original_address, t8_original_size, overlap.begin, size,
                                 static_cast<u32>(overlap.ids.size()), t8_source);
#endif
    std::optional<Buffer> new_buffer;
    if (TryMakeBuffer"""
    branch = _once(branch, old, new)

    # --- CreateBuffer: assign identity and emit BUFFER_CREATE before the join ---
    old = """    const BufferId new_buffer_id = slot_buffers.insert(std::move(*new_buffer));
    for (const BufferId overlap_id : overlap.ids) {
        JoinOverlap(new_buffer_id, overlap_id, !overlap.has_stream_leap);
    }
    Register(new_buffer_id);
"""
    new = """    const BufferId new_buffer_id = slot_buffers.insert(std::move(*new_buffer));
#ifdef T8_GC_PREVENTIVE
    {
        Buffer& new_buffer_ref = slot_buffers[new_buffer_id];
        new_buffer_ref.trace_id = new_buffer_id.index;
        new_buffer_ref.trace_gen = ++t8_trace_next_gen;
        T8EvtBufCreate create_evt{};
        create_evt.id = new_buffer_id.index;
        create_evt.gen = new_buffer_ref.trace_gen;
        create_evt.guest_addr = new_buffer_ref.CpuAddr();
        create_evt.size = static_cast<u32>(new_buffer_ref.SizeBytes());
        create_evt.usage = static_cast<u16>(new_buffer_ref.usage);
        create_evt.dedicated = 0;
        create_evt.reserved = 0;
        T8TraceEmit(T8_KIND_BUF_CREATE, gc_tick, create_evt);
        t8_request.complete(create_evt.id, create_evt.gen, 0);
    }
#endif
    for (const BufferId overlap_id : overlap.ids) {
        JoinOverlap(new_buffer_id, overlap_id, !overlap.has_stream_leap);
    }
    Register(new_buffer_id);
"""
    branch = _once(branch, old, new)

    # --- JoinOverlap: logical absorption (VMA release is the deferred destroy) --
    old = """    new_buffer.dma_exposed = new_buffer.dma_exposed || overlap.dma_exposed;
"""
    new = """    new_buffer.dma_exposed = new_buffer.dma_exposed || overlap.dma_exposed;
#ifdef T8_GC_PREVENTIVE
    {
        T8EvtJoin join_evt{};
        join_evt.new_id = new_buffer_id.index;
        join_evt.new_gen = new_buffer.trace_gen;
        join_evt.overlap_id = overlap_id.index;
        join_evt.overlap_gen = overlap.trace_gen;
        join_evt.new_addr = new_buffer.CpuAddr();
        join_evt.new_size = static_cast<u32>(new_buffer.SizeBytes());
        join_evt.overlap_size = static_cast<u32>(overlap.SizeBytes());
        overlap.trace_destroy_cause = 1;
        T8TraceEmit(T8_KIND_JOIN, gc_tick, join_evt);
    }
#endif
"""
    branch = _once(branch, old, new)

    # --- DeleteBuffer: physical VMA release in the deferred erase --------------
    old = """    scheduler.DeferOperation([this, buffer_id] { slot_buffers.erase(buffer_id); });
"""
    new = """    scheduler.DeferOperation([this, buffer_id] {
#ifdef T8_GC_PREVENTIVE
        Buffer& doomed = slot_buffers[buffer_id];
        T8EvtBufDestroy destroy_evt{};
        destroy_evt.id = buffer_id.index;
        destroy_evt.gen = doomed.trace_gen;
        destroy_evt.cause = doomed.trace_destroy_cause;
        destroy_evt.reserved[0] = 0;
        destroy_evt.reserved[1] = 0;
        destroy_evt.reserved[2] = 0;
        destroy_evt.size = static_cast<u32>(doomed.SizeBytes());
        T8TraceEmit(T8_KIND_BUF_DESTROY, gc_tick, destroy_evt);
#endif
        slot_buffers.erase(buffer_id);
    });
"""
    branch = _once(branch, old, new)

    # --- TouchBuffer: LRU_UPDATE after every touch (also first use) ------------
    old = """void BufferCache::TouchBuffer(const Buffer& buffer) {
    lru_cache.Touch(buffer.LRUId(), gc_tick);
}
"""
    new = """void BufferCache::TouchBuffer(const Buffer& buffer) {
    lru_cache.Touch(buffer.LRUId(), gc_tick);
#ifdef T8_GC_PREVENTIVE
    Buffer& mut = const_cast<Buffer&>(buffer);
    mut.trace_lru_tick = gc_tick;
    T8EvtLruUpdate lru_evt{};
    lru_evt.id = buffer.trace_id;
    lru_evt.gen = buffer.trace_gen;
    lru_evt.lru_tick = gc_tick;
    T8TraceEmit(T8_KIND_LRU_UPDATE, gc_tick, lru_evt);
#endif
}
"""
    branch = _once(branch, old, new)

    # --- ChangeRegister insert: initial LRU tick --------------------------------
    old = """        total_used_memory += Common::AlignUp(size, CACHING_PAGESIZE);
        buffer.SetLRUId(lru_cache.Insert(buffer_id, gc_tick));
"""
    new = """        total_used_memory += Common::AlignUp(size, CACHING_PAGESIZE);
        buffer.SetLRUId(lru_cache.Insert(buffer_id, gc_tick));
#ifdef T8_GC_PREVENTIVE
        buffer.trace_lru_tick = gc_tick;
#endif
"""
    branch = _once(branch, old, new)

    # --- uses_dma path: DMA_MARK -------------------------------------------------
    old = """        buffer.dma_exposed = true;
        VAddr start = std::max(buffer.CpuAddr(), device_addr);
"""
    new = """#ifdef T8_GC_PREVENTIVE
        if (!buffer.dma_exposed) {
            ++t8_dma_marked_count;
            t8_dma_marked_bytes += buffer.SizeBytes();
        }
#endif
        buffer.dma_exposed = true;
#ifdef T8_GC_PREVENTIVE
        {
            T8EvtDmaMark dma_evt{};
            dma_evt.id = buffer.trace_id;
            dma_evt.gen = buffer.trace_gen;
            T8TraceEmit(T8_KIND_DMA_MARK, gc_tick, dma_evt);
        }
#endif
        VAddr start = std::max(buffer.CpuAddr(), device_addr);
"""
    branch = _once(branch, old, new)

    old = """void BufferCache::RunGarbageCollector() {
    SCOPE_EXIT {"""
    new = """void BufferCache::RunGarbageCollector() {
#ifdef T8_GC_PREVENTIVE
    if (instance.CanReportMemoryUsage()) total_used_memory = instance.GetDeviceMemoryUsage();
    auto& sample = t8_submit_work;
    sample.version = LIFT_GC_SUBMIT_VERSION;
    sample.size = sizeof(sample);
    sample.submit = gc_tick;
    sample.age_period_submits = 32;
    sample.dma_marked_count = std::exchange(t8_dma_marked_count, 0);
    sample.dma_marked_bytes = std::exchange(t8_dma_marked_bytes, 0);
    sample.evicted_bytes = sample.evicted_count = sample.omitted_bytes = sample.omitted_count = 0;
    for (auto& bytes : sample.omitted_reason_bytes) bytes = 0;
    if (gc_tick % 32 == 0) {
        sample.age_sample_submit = gc_tick;
        sample.age_threshold = std::min<u64>(total_used_memory >= critical_gc_memory ? 80 : 160, gc_tick);
#ifdef T8_BUFFER_GC_HOST_TEST
        if (std::getenv("T8_FORCE_BUFFER_GC")) sample.age_threshold = 0;
#endif
        for (auto& bytes : sample.age_bytes) bytes = 0;
        sample.eligible_clean_bytes = sample.eligible_clean_count = 0;
        lru_cache.ForEachItemBelow(gc_tick, [&](BufferId id) {
            const Buffer& b = slot_buffers[id];
            const u64 age = gc_tick - b.trace_lru_tick;
            const unsigned bucket = age < 32 ? 0 : age < 80 ? 1 : age < 160 ? 2 : age < 320 ? 3 : 4;
            sample.age_bytes[bucket] += b.SizeBytes();
            if (age >= sample.age_threshold && !b.is_picked && !b.dma_exposed &&
                !memory_tracker->IsRegionGpuModified(b.CpuAddr(), b.SizeBytes()) &&
                !gpu_modified_ranges.Intersects(b.CpuAddr(), b.SizeBytes()) &&
                !memory_tracker->IsRegionCpuModified(b.CpuAddr(), b.SizeBytes()) &&
                !texture_cache.HasGpuModifiedImageInRegion(b.CpuAddr(), b.SizeBytes())) {
                sample.eligible_clean_bytes += b.SizeBytes();
                ++sample.eligible_clean_count;
            }
        });
    }
    SCOPE_EXIT {
        T8TraceEmit(14, sample.submit, sample);
        if (!t8_submit_lock.test_and_set(std::memory_order_acquire)) {
            t8_submit_latest = sample;
            t8_submit_valid = true;
            t8_submit_lock.clear(std::memory_order_release);
        }
    };
#endif
    SCOPE_EXIT {"""
    branch = _once(branch, old, new)

    # --- RunGarbageCollector: GC_BEGIN after config is computed ------------------
    old = """#ifdef T8_GC_PREVENTIVE
    u64 preventive_evicted_bytes = 0;
    u64 preventive_omitted_bytes = 0;
    int lru_scanned = 0;
#ifdef T8_BUFFER_GC_HOST_TEST
    u32 lru_visits = 0, lru_quota_guard = 0, lru_scan_guard = 0;
#endif
#endif
"""
    new = """#ifdef T8_GC_PREVENTIVE
    u64 preventive_evicted_bytes = 0;
    u64 preventive_omitted_bytes = 0;
    int lru_scanned = 0;
#ifdef T8_BUFFER_GC_HOST_TEST
    u32 lru_visits = 0, lru_quota_guard = 0, lru_scan_guard = 0;
#endif
    const u32 t8_gc_id = static_cast<u32>(++t8_trace_next_gc);
    u32 t8_evicted_count = 0;
    u32 t8_omitted_count = 0;
    {
        T8EvtGcBegin begin_evt{};
        begin_evt.gc_id = t8_gc_id;
        begin_evt.flags = (force_test_gc ? 1u : 0u) | (aggressive ? 2u : 0u);
        begin_evt.total_used_memory = total_used_memory;
        begin_evt.min_gc_memory = trigger_gc_memory;
        begin_evt.critical_gc_memory = critical_gc_memory;
        begin_evt.ticks_to_destroy = ticks_to_destroy;
        begin_evt.max_deletions = static_cast<u32>(max_deletions);
        begin_evt.scan_limit = 512;
        T8TraceEmit(T8_KIND_GC_BEGIN, gc_tick, begin_evt);
    }
#endif
"""
    branch = _once(branch, old, new)

    # --- clean_up: CANDIDATE_STATE before the filter, GC_DECISION at both ends ---
    old = """        const bool image_overlap =
            texture_cache.HasGpuModifiedImageInRegion(cpu_addr, size_bytes);
        if (buffer.is_picked || tracker_gpu_modified || range_gpu_modified || cpu_modified ||
            buffer.dma_exposed || image_overlap) {
"""
    new = """        const bool image_overlap =
            texture_cache.HasGpuModifiedImageInRegion(cpu_addr, size_bytes);
        const u8 t8_exclusions =
            (buffer.is_picked ? 0x20u : 0u) |
            (tracker_gpu_modified ? 0x01u : 0u) |
            (range_gpu_modified ? 0x02u : 0u) |
            (cpu_modified ? 0x04u : 0u) |
            (buffer.dma_exposed ? 0x08u : 0u) |
            (image_overlap ? 0x10u : 0u);
        {
            T8EvtCandidate cand_evt{};
            cand_evt.gc_id = t8_gc_id;
            cand_evt.id = buffer_id.index;
            cand_evt.gen = buffer.trace_gen;
            cand_evt.lru_tick = buffer.trace_lru_tick;
            cand_evt.exclusions = t8_exclusions;
            cand_evt.reserved[0] = 0;
            cand_evt.reserved[1] = 0;
            cand_evt.reserved[2] = 0;
            T8TraceEmit(T8_KIND_CANDIDATE, gc_tick, cand_evt);
        }
        if (buffer.is_picked || tracker_gpu_modified || range_gpu_modified || cpu_modified ||
            buffer.dma_exposed || image_overlap) {
"""
    branch = _once(branch, old, new)

    old = """            buffer.dma_exposed || image_overlap) {
            preventive_omitted_bytes += size_bytes;
            return false;
        }
        --max_deletions;
        preventive_evicted_bytes += size_bytes;
        // Mark CPU-modified immediately so the next ObtainBuffer re-uploads the exact
        // guest bytes (identical reconstruction even though the guest hash is unchanged).
        memory_tracker->MarkRegionAsCpuModified(cpu_addr, size_bytes);
        DeleteBuffer(buffer_id);
"""
    new = """            buffer.dma_exposed || image_overlap) {
            preventive_omitted_bytes += size_bytes;
            ++t8_omitted_count;
            sample.omitted_bytes += size_bytes;
            ++sample.omitted_count;
            for (unsigned bit = 0; bit < 6; ++bit)
                if (t8_exclusions & (1u << bit)) sample.omitted_reason_bytes[bit] += size_bytes;
            {
                T8EvtGcDecision omit_evt{};
                omit_evt.gc_id = t8_gc_id;
                omit_evt.id = buffer_id.index;
                omit_evt.gen = buffer.trace_gen;
                omit_evt.decision = 0;
                omit_evt.reason = t8_exclusions;
                omit_evt.reserved = 0;
                omit_evt.bytes = static_cast<u32>(size_bytes);
                T8TraceEmit(T8_KIND_GC_DECISION, gc_tick, omit_evt);
            }
            return false;
        }
        --max_deletions;
        preventive_evicted_bytes += size_bytes;
        ++t8_evicted_count;
        sample.evicted_bytes += size_bytes;
        ++sample.evicted_count;
        // Mark CPU-modified immediately so the next ObtainBuffer re-uploads the exact
        // guest bytes (identical reconstruction even though the guest hash is unchanged).
        memory_tracker->MarkRegionAsCpuModified(cpu_addr, size_bytes);
        buffer.trace_destroy_cause = 0;
        {
            T8EvtGcDecision evict_evt{};
            evict_evt.gc_id = t8_gc_id;
            evict_evt.id = buffer_id.index;
            evict_evt.gen = buffer.trace_gen;
            evict_evt.decision = 1;
            evict_evt.reason = 0;
            evict_evt.reserved = 0;
            evict_evt.bytes = static_cast<u32>(size_bytes);
            T8TraceEmit(T8_KIND_GC_DECISION, gc_tick, evict_evt);
        }
        DeleteBuffer(buffer_id);
"""
    branch = _once(branch, old, new)

    # --- RunGarbageCollector: GC_END after the traversal -------------------------
    old = """        if (++lru_scanned > 512) {
#ifdef T8_BUFFER_GC_HOST_TEST
            ++lru_scan_guard;
#endif
            return true;
        }
#endif
        return clean_up(buffer_id);
    });
"""
    new = """        if (++lru_scanned > 512) {
#ifdef T8_BUFFER_GC_HOST_TEST
            ++lru_scan_guard;
#endif
            return true;
        }
#endif
        return clean_up(buffer_id);
    });
#ifdef T8_GC_PREVENTIVE
    {
        T8EvtGcEnd end_evt{};
        end_evt.gc_id = t8_gc_id;
        end_evt.candidates = static_cast<u32>(lru_scanned);
        end_evt.stop_reason = lru_scanned > 512 ? 1u : (max_deletions == 0 ? 0u : 2u);
        end_evt.reserved[0] = 0;
        end_evt.reserved[1] = 0;
        end_evt.reserved[2] = 0;
        end_evt.evicted_count = t8_evicted_count;
        end_evt.evicted_bytes = preventive_evicted_bytes;
        end_evt.omitted_count = t8_omitted_count;
        end_evt.omitted_bytes = preventive_omitted_bytes;
        T8TraceEmit(T8_KIND_GC_END, gc_tick, end_evt);
    }
#endif
"""
    branch = _once(branch, old, new)

    save(rel, _rewrap(preamble, cond, branch, original))
