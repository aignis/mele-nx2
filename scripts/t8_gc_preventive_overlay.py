"""Preventive GC overlay (NRO 10 first cut): clean-only victim filter.

Runs after t8_gc_g4_overlay. buffer.h and buffer_cache.cpp are already
switch-wrapped, so this overlay edits only the active branch via _unwrap/_rewrap.

When T8_GC_PREVENTIVE is defined, RunGarbageCollector's clean_up only reclaims
victims whose entire range is clean. A victim is clean when it has:
  - no live reference (is_picked),
  - no pending GPU write (both the page tracker AND gpu_modified_ranges),
  - no DMA/BDA exposure (persistent dma_exposed mark, set in the uses_dma path),
  - no overlapping GPU-modified texture image,
  - no guest CPU write since the buffer was built (CPU-modified).
Any state that cannot be certified omits the whole victim and no readback is
attempted (the OOM/readback recovery path is a separate cut). Omitted victims do
not consume the deletion quota and the LRU traversal is capped.

An evicted clean buffer is marked CPU-modified immediately, so the next
ObtainBuffer re-uploads the exact guest bytes (identical reconstruction even
though the dirty scanner sees an unchanged guest hash).

When T8_GC_PREVENTIVE is not defined the existing readback path is unchanged.
"""
from pathlib import Path


def _once(text, old, new):
    if text.count(old) != 1:
        raise RuntimeError("preventive anchor count " + str(text.count(old)) + ": " + repr(old[:90]))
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
    # Fix bool callback stop detection in the generated shared LRU only.
    lru = (upstream / "src/common/lru_cache.h").read_text()
    lru = _once(lru, "std::invoke_result<Func, ObjectType>",
                "std::invoke_result_t<Func&, ObjectType&>")
    save("common/lru_cache.h", lru)

    def generated(rel):
        base = root / "src" if rel.endswith(".cpp") else root / "include"
        return (base / rel).read_text()

    # --- buffer.h: persistent DMA/BDA exposure mark -----------------------------
    rel = "video_core/buffer_cache/buffer.h"
    preamble, cond, branch, original = _unwrap(generated(rel))
    old = "    bool is_picked{};\n    bool is_coherent{};\n    bool is_deleted{};\n"
    new = ("    bool is_picked{};\n    bool is_coherent{};\n    bool is_deleted{};\n"
           "    bool dma_exposed{};\n")
    branch = _once(branch, old, new)
    save(rel, _rewrap(preamble, cond, branch, original))

    rel = "video_core/buffer_cache/buffer_cache.cpp"
    preamble, cond, branch, original = _unwrap(generated(rel))

    # --- mark buffers touched by the uses_dma path as DMA-exposed ---------------
    old = """    ForEachBufferInRange(device_addr, size, [&](BufferId buffer_id, Buffer& buffer) {
        RENDERER_TRACE;
        VAddr start = std::max(buffer.CpuAddr(), device_addr);
        VAddr end = std::min(buffer.CpuAddr() + buffer.SizeBytes(), device_addr_end);
        u32 size = static_cast<u32>(end - start);
        SynchronizeBuffer(buffer, start, size, false, false);
    });
"""
    new = """    ForEachBufferInRange(device_addr, size, [&](BufferId buffer_id, Buffer& buffer) {
        RENDERER_TRACE;
        // A DMA shader writes via the BDA page table without marking any tracker, so a
        // buffer synchronized here may later look clean while the GPU still owns data.
        // Persist the exposure so the preventive GC conserves the whole buffer.
        buffer.dma_exposed = true;
        VAddr start = std::max(buffer.CpuAddr(), device_addr);
        VAddr end = std::min(buffer.CpuAddr() + buffer.SizeBytes(), device_addr_end);
        u32 size = static_cast<u32>(end - start);
        SynchronizeBuffer(buffer, start, size, false, false);
    });
"""
    branch = _once(branch, old, new)

    # --- JoinOverlap: propagate dma_exposed to the replacement -----------------
    old = """    Buffer& new_buffer = slot_buffers[new_buffer_id];
    Buffer& overlap = slot_buffers[overlap_id];
    if (accumulate_stream_score) {
        new_buffer.IncreaseStreamScore(overlap.StreamScore() + 1);
    }
"""
    new = """    Buffer& new_buffer = slot_buffers[new_buffer_id];
    Buffer& overlap = slot_buffers[overlap_id];
    // The joined buffer inherits DMA/BDA exposure from every absorbed buffer: its
    // copied bytes may have been written by a DMA shader via the BDA page table
    // without marking either tracker, so the replacement must stay dirty.
    new_buffer.dma_exposed = new_buffer.dma_exposed || overlap.dma_exposed;
    if (accumulate_stream_score) {
        new_buffer.IncreaseStreamScore(overlap.StreamScore() + 1);
    }
"""
    branch = _once(branch, old, new)

    # --- counter declarations --------------------------------------------------
    old = "    int max_deletions = force_test_gc ? 64 : (aggressive ? 64 : 32);\n"
    new = old + """#ifdef T8_GC_PREVENTIVE
    u64 preventive_evicted_bytes = 0;
    u64 preventive_omitted_bytes = 0;
    int lru_scanned = 0;
#ifdef T8_BUFFER_GC_HOST_TEST
    u32 lru_visits = 0, lru_quota_guard = 0, lru_scan_guard = 0;
#endif
#endif
"""
    branch = _once(branch, old, new)

    # --- clean-only victim filter ----------------------------------------------
    old = """        --max_deletions;
        Buffer& buffer = slot_buffers[buffer_id];
#ifdef T8_BUFFER_GC_HOST_TEST
        if (std::getenv("T8_GC_PATTERN_TEST")) {
"""
    new = """        Buffer& buffer = slot_buffers[buffer_id];
#ifdef T8_GC_PREVENTIVE
        // Preventive GC (NRO 10 first cut): reclaim only fully-clean victims. Any
        // uncertain state omits the whole victim; no readback is attempted here
        // (the OOM/readback recovery path is a separate cut).
        const VAddr cpu_addr = buffer.CpuAddr();
        const u64 size_bytes = buffer.SizeBytes();
        const bool tracker_gpu_modified =
            memory_tracker->IsRegionGpuModified(cpu_addr, size_bytes);
        const bool range_gpu_modified = gpu_modified_ranges.Intersects(cpu_addr, size_bytes);
        const bool cpu_modified = memory_tracker->IsRegionCpuModified(cpu_addr, size_bytes);
        const bool image_overlap =
            texture_cache.HasGpuModifiedImageInRegion(cpu_addr, size_bytes);
        if (buffer.is_picked || tracker_gpu_modified || range_gpu_modified || cpu_modified ||
            buffer.dma_exposed || image_overlap) {
            preventive_omitted_bytes += size_bytes;
            return false;
        }
        --max_deletions;
        preventive_evicted_bytes += size_bytes;
        // Mark CPU-modified immediately so the next ObtainBuffer re-uploads the exact
        // guest bytes (identical reconstruction even though the guest hash is unchanged).
        memory_tracker->MarkRegionAsCpuModified(cpu_addr, size_bytes);
        DeleteBuffer(buffer_id);
#else
        --max_deletions;
#ifdef T8_BUFFER_GC_HOST_TEST
        if (std::getenv("T8_GC_PATTERN_TEST")) {
"""
    branch = _once(branch, old, new)

    old = """        // InvalidateMemory(buffer.CpuAddr(), buffer.SizeBytes());
        DownloadBufferMemory<true>(buffer, buffer.CpuAddr(), buffer.SizeBytes());
        DeleteBuffer(buffer_id);
        // Do not let the next victim reuse a wrapped staging range before this
"""
    new = """        // InvalidateMemory(buffer.CpuAddr(), buffer.SizeBytes());
        DownloadBufferMemory<true>(buffer, buffer.CpuAddr(), buffer.SizeBytes());
        DeleteBuffer(buffer_id);
#endif
        // Do not let the next victim reuse a wrapped staging range before this
"""
    branch = _once(branch, old, new)

    # --- cap the LRU traversal and report counters -----------------------------
    old = """    lru_cache.ForEachItemBelow(gc_tick - ticks_to_destroy, [&](BufferId buffer_id) {
        if (max_deletions == 0) return true;
        return clean_up(buffer_id);
    });
"""
    new = """    lru_cache.ForEachItemBelow(gc_tick - ticks_to_destroy, [&](BufferId buffer_id) {
#if defined(T8_GC_PREVENTIVE) && defined(T8_BUFFER_GC_HOST_TEST)
        ++lru_visits;
        if (max_deletions == 0) { ++lru_quota_guard; return true; }
#else
        if (max_deletions == 0) return true;
#endif
#ifdef T8_GC_PREVENTIVE
        // Bound the traversal: when the oldest victims are all ineligible, do not walk
        // the whole cache every OnSubmit.
        if (++lru_scanned > 512) {
#ifdef T8_BUFFER_GC_HOST_TEST
            ++lru_scan_guard;
#endif
            return true;
        }
#endif
        return clean_up(buffer_id);
    });
#ifdef T8_GC_PREVENTIVE
#ifdef T8_BUFFER_GC_HOST_TEST
    std::fprintf(stderr, "T8_LRU_VISITS visits=%u examined=%u scan_guard=%u quota_guard=%u\\n",
                 lru_visits, lru_visits-lru_scan_guard-lru_quota_guard,
                 lru_scan_guard, lru_quota_guard);
    std::fprintf(stderr, "T8_GC_PREVENTIVE_EVICTED bytes=%llu\\n",
                 (unsigned long long)preventive_evicted_bytes);
    std::fprintf(stderr, "T8_GC_PREVENTIVE_OMITTED bytes=%llu\\n",
                 (unsigned long long)preventive_omitted_bytes);
#else
    LOG_INFO(Render_Vulkan, "GC preventive evicted={} omitted={}", preventive_evicted_bytes,
             preventive_omitted_bytes);
#endif
#endif
"""
    branch = _once(branch, old, new)

    save(rel, _rewrap(preamble, cond, branch, original))
