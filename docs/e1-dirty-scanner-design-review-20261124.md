# Independent review: Investigador scanner design vs dirty-check B1/B2

Scope: read-only review of the proposed design (XXH3 hash per 4 KiB page, called from
SynchronizeBuffer and RefreshImage, on change call Rasterizer::InvalidateMemory, never
unmark GPU explicitly). Reference source: shadPS4 f952ac20 at
/home/icasula/e3-t5-f952-20261123/upstream/src/video_core (U below). Switch shim returns
GpuReadbacksMode::Disabled (e3-t8-videocore include/core/emulator_settings.h:10) and the
PageManager is a no-op (integration scripts/t8_prepare_overlay.py:29-45).
Verdict: AGREE in principle, with four conditions (R1-R4). Without each, there is a concrete
counterexample below. Nothing was implemented or run.

## Facts checked

- Upload is whole 4 KiB pages, not the queried range. RegionManager::ForEachModifiedRange
  calls func with whole pages (U/buffer_cache/region_manager.h:135); SynchronizeBuffer turns
  each into a copy (U/buffer_cache/buffer_cache.cpp:668-679) and UploadCopies copies whole
  pages from guest (:723-749). Buffers are 16 KiB aligned (:602-603) so pages stay in bounds.
  A 4 KiB scanner page therefore equals the unit that gets reuploaded.
- Upstream Disabled semantics: InvalidateRegion never flushes when Disabled and only sets the
  CPU bit (U/buffer_cache/memory_tracker.h:68-87); GPU bits are never cleared there. The next
  sync overwrites the whole page in the GPU buffer from guest bytes, losing GPU-only data on
  that page. The design (no explicit GPU unmark) reproduces exactly that. Disabled also means
  no ReadMemory/SendCommand from the GPU thread, so no self-wait on liverpool.
- B2 re-evaluated: my case 1 (A at +0..255, B at +8192 in one 16 KiB page) is fixed, they are
  different 4 KiB pages. Same-4 KiB-page sharing still clobbers GPU-only A; that is upstream
  Disabled behaviour and must be documented, not a blocker. I withdraw the stricter
  "byte-exact ownership" demand of B2; the 16 KiB expansion and the explicit GpuModified
  clear of ab282fd5 remain rejected.
- B1 re-evaluated: putting the hook in SynchronizeBuffer covers ObtainBuffer, CopyBuffer src/dst
  (:317-345), ObtainBufferForImage cached path (:426-431) and SynchronizeBuffersInRange. Stream
  and staging paths (:411, :440) copy live guest memory and need no scan. B1 is closed only if R2.

## Conditions and counterexamples

R1 Reentrancy. UpdateImage holds TextureCache::mutex, a std::mutex (U/texture_cache/
texture_cache.h:115,348) -> RefreshImage -> ObtainBufferForImage (texture_cache.cpp:777) ->
SynchronizeBuffer -> scan -> Rasterizer::InvalidateMemory (vk_rasterizer.cpp:1084-1090) ->
TextureCache::InvalidateMemory scoped_lock{mutex} (texture_cache.cpp:127): self-deadlock.
recursive_mutex is acceptable (InvalidateMemory only flags/untracks, never creates or frees
images, Image::Upload clears Dirty after the synced copy). Second lock: the scan must run
before ForEachUploadRange, because that holds RegionManager::lock (non-recursive SpinLock or
AdaptiveMutex, region_manager.h:23-25,160; memory_tracker.h:96) and InvalidateRegion takes it.
mapped_ranges_mutex is already RecursiveSharedLock (vk_rasterizer.cpp:435,1118), fine.
Do not route through lift_vc_invalidate_checked from the GPU thread (bridge_lock order).

R2 Placement in RefreshImage. RefreshImage returns early when not Dirty (texture_cache.cpp:702).
Without traps a clean image is never dirtied, so a scan only inside SynchronizeBuffer never runs
and B1 case 1 stays stale. The image scan must run before line 702.

R3 Same-epoch writes. If pages are memoized as scanned per submit epoch: draw1 reads VB page P
(scan h0), then WAIT_REG_MEM on a label, guest writes P and then the label (the pattern seen
in #490), draw2 in the same DCB reads P -> memo skips -> stale; upstream would have faulted.
The memo must be reset at least at every WAIT_REG_MEM completion (and any CP wait that lets the
guest run), or not used. Baseline TOCTOU: the GPU thread runs concurrently with guest threads;
if the baseline hash is taken from live guest memory after CopySparseMemory, a write between
copy and hash is blessed forever. Hash the staged bytes (or hash before copying).

R4 Shared shadow. One hash per page shared by buffer and image paths is correct only if every
detected change calls the full Rasterizer::InvalidateMemory (buffer + texture) before the shadow
is updated. Updating the shadow when InvalidateMemory returned false (not IsMapped, :1085) or
via a deferred/queued invalidation loses the change for every other consumer.

## Budget: correctness effect, not an optimization

A per-epoch byte budget that leaves consumed pages unscanned has two failure modes. Skipping
them returns stale CPU data for as long as the budget is exhausted (e.g. a DMA shader triggers
SynchronizeBuffersInRange over all mapped ranges, vk_rasterizer.cpp:433-439, every draw).
Conservatively invalidating them instead is not neutral either: under Disabled it overwrites
GPU-only data in those pages with stale guest bytes. So no budget on pages consumed by the
current draw; a budget is only acceptable for pages not read in this epoch.

## Minimum tests to accept

B1 cases 1-2 and B2 case 1 from e1-dirty-check-review-20261124.md on the real overlay; plus
R1 (UpdateImage over a cached buffer with a CPU change, must not hang), R3 (two reads of one
page split by a WAIT_REG_MEM with a CPU write in between, second read must see new bytes),
and the documented same-4 KiB-page clobber as an expected upstream-equivalent result.
