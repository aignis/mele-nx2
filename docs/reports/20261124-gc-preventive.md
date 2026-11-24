# Host GC preventive (NRO 10 first cut): clean-only victim filter

Base: a51363f2 (`origin/e3/t8b-gc-g3-g4`). Separate delta on top of the G4 partial cut;
the OOM/readback recovery path stays untouched for the Investigator's verdict.

## What changed

New overlay `scripts/t8_gc_preventive_overlay.py`, wired into `t8_prepare_overlay.py` after G4.
It edits only the active (switch-wrapped) branch of `buffer.h` and `buffer_cache.cpp`, and is
compiled under `-DT8_GC_PREVENTIVE` (off by default; the existing readback path is unchanged
when the macro is absent).

- `Buffer::dma_exposed` (buffer.h): persistent mark set in `SynchronizeBuffersInRange`, the
  only call site of which is the `uses_dma` path of `BindResources`. A DMA shader writes via
  the BDA page table without marking either tracker, so any buffer touched by that path can
  look clean while the GPU still owns data.
- `RunGarbageCollector` clean-up, `T8_GC_PREVENTIVE` branch: a victim is evicted only when its
  entire range is certified clean:
  - `!is_picked` (no live reference),
  - `!memory_tracker->IsRegionGpuModified(cpu, size)` (no pending GPU write, page tracker),
  - `!gpu_modified_ranges.Intersects(cpu, size)` (no pending GPU write, range set),
  - `!memory_tracker->IsRegionCpuModified(cpu, size)` (no guest CPU write since build),
  - `!buffer.dma_exposed` (no DMA/BDA exposure),
  - `!texture_cache.HasGpuModifiedImageInRegion(cpu, size)` (no overlapping GPU-modified image).
  Any uncertain state omits the whole victim before `--max_deletions`, so ineligible victims do
  not consume the deletion quota; the LRU traversal is capped at 512 visits.
- On clean eviction the range is marked `MarkRegionAsCpuModified(cpu, size)` immediately (this
  path has no readback callback), so the next `ObtainBuffer` re-uploads the exact guest bytes
  even though the dirty scanner sees an unchanged guest hash.
- Evicted and omitted bytes are reported separately (`T8_GC_PREVENTIVE_EVICTED`,
  `T8_GC_PREVENTIVE_OMITTED` on the host; `LOG_INFO` on Switch).

## Test

`tests/t8_gc_preventive_test.cpp` + `scripts/t8_gc_preventive_test.py` (a copy of the G3 recipe
with `-DT8_GC_PREVENTIVE` in both the closure and test flags, and `T8_FORCE_BUFFER_GC=1`). It
builds the full stack (Liverpool, Instance, Scheduler, Rasterizer), identity-maps an 8 MiB
guest arena, and on the GPU thread drives three 64 KiB buffers:

- A: `ObtainBuffer(addr, size, /*is_written=*/true)` -> pending GPU write -> omitted/preserved.
- B: `ObtainBuffer(addr, size, false)` on unchanged guest memory -> clean -> evicted, then
  re-obtained and read back with `ReadMemory`; compared byte-for-byte against the original
  pattern (`T8_GC_PREVENTIVE_COMPARED`).
- C: `ObtainBuffer(addr, size, false)` then `SynchronizeBuffersInRange` (the uses_dma mark) ->
  DMA-exposed -> omitted/preserved.

## Results

PASS. Evidence dir `/home/icasula/e3-gc-prev-test-20261124-1810` (run.log, results.json).
Binary SHA256 `715691846b04efe9813171fa724a18a988d9a210667c0c027a685fdf6ba1c145`.
Counters, recorded separately:

- evicted bytes = 65536 (the clean 64 KiB victim reclaimed);
- omitted bytes = 131072 (the GPU-modified and the DMA-exposed 64 KiB victims preserved);
- compared bytes = 65536 (the reconstructed clean buffer verified byte-identical).

0 new validation VUIDs (only the pre-existing `VUID-VkDeviceCreateInfo-pNext-pNext`),
203 closure objects rebuilt, 19 sirit archive members replaced, no unselected layout consumers.

Reproduce with `T8_BUILD_JOBS=2 python3 scripts/t8_gc_preventive_test.py <fresh-ext4-dir>`.

## Coverage split

- Covered by this f952 host bank: the clean-only filter (tracker + range set + `dma_exposed` +
  image-overlap + `is_picked` + CPU-modified), quota-before-delete, LRU cap, immediate
  CPU-modified marking, and byte-identical reconstruction.
- Depends on the official backend drain (Switch composition, not this host recipe): waiting for
  priority pending texture downloads in `Context::drain()` (the §2 hole), so an async texture
  download cannot write guest memory after the HLE returns. Not exercised by this host test.
