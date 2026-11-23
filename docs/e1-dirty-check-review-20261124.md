# Independent review: dirty-check ab282fd5

Verdict: NOT ACCEPTED for integration. Reviewed ab282fd58d7cd17444ac6c46b8a3f762422eecd5
relative to O2 base32039a128a9b0987f84409efa81901c72e84bf2d. This is a review note;
no implementation or regression-test code was changed. Existing short unit binary
/home/icasula/e3-t8b-dirty-check-v2-20261123/dirty_check_o2 was rerun and passes.

## B1: dirty-check does not cover cached image/copy inputs

Committed location:scripts/t8_prepare_overlay.py:153,162,169. It inserts
CheckRange and SnapshotGpuModified only in BufferCache::ObtainBuffer.
Pristine f952 video_core/buffer_cache/buffer_cache.cpp:425-434 implements
ObtainBufferForImage's cached fast path through SynchronizeBuffer directly.
That function is unchanged by the overlay. CopyBuffer also directly calls
SynchronizeBuffer on its source/destination at f952 lines334/343 and marks
GPU ownership at344 without the new snapshot.

Consequence:the image check at scripts/t8_prepare_overlay.py:198 detects CPU
change and sets CpuDirty,but RefreshImage's upload through an already cached
buffer may still copy old GPU bytes. At:234 the image hash can then be updated
to the new CPU bytes despite that stale upload,masking later retries.

Minimum real-cache regressions to add:
1. Cache a64KiB CPU buffer initialized0x11 using ObtainBuffer;create/upload an
   R8 texture over the same64KiB and make both caches clean. Change byte32768
   directly in guest to0xAB without invalidate. Advance submit epoch and
   UpdateImage. Read back texture byte32768:must be0xAB,not0x11. Repeat next
   epoch to ensure the stored hash cannot bless stale contents.
2. Cache a64KiB source buffer;use a GPU-owned destination to force CopyBuffer's
   GPU path. Mutate the source directly on CPU between submits. CopyBuffer must
   consume the changed source even though it bypasses ObtainBuffer. Verify the
   destination readback and snapshot/ownership bookkeeping after that GPU write.

Required correction:cover all relevant upload/synchronization entrypoints,
including ObtainBufferForImage/CopyBuffer;do not rely on the simulated
ObtainBuffer-only test. Preserve GPU ownership when establishing new snapshots.

## B2: hashing and clearing ownership outside the requested range

renderer/switch_videocore/include/t8_dirty_check.h:66-67 expands every queried
range to a complete16KiB page. At:77-81,any hash change clears GpuModified and
marks CPU dirty for that entire page,including bytes outside the queried
resource. scripts/t8_prepare_overlay.py:165-166 forwards those expanded ranges
directly to MemoryTracker. A CPU write to neighboring resourceB can therefore
cause unchanged GPU-owned resourceA to be reuploaded from stale guest bytes.

Minimum ownership/boundary regressions to add:
1. In one aligned16KiB page,put GPU resourceA at+0..255 and CPU resourceB at
   +8192..8447. Obtain A for write so its CPU snapshot exists;GPU-write A to0x77
   without guest readback. CPU-write only B. Advance epoch and obtain A readonly.
   A must remain0x77 and GPU-owned;the unchanged guest copy ofA must not upload.
2. Repeat with a queried resource straddling a16KiB boundary and CPU changes
   immediately before/after its bounds. Neither neighboring GPU resource may
   lose ownership. Exercise partial mapped spans and first/last arena pages;
   the tracker must avoid out-of-range reads and must not silently miss valid
   in-range CPU changes. These boundary variants are requested coverage,not
   additional confirmed defects beyond the ownership issue above.

Required correction:ownership invalidation must follow changed owned ranges,
not infer that all GPU bytes in a page were CPU-written from one page hash.

## Existing evidence and its limits

Epoch increment per submitted DCB/CCB pair plus synchronous drain is coherent.
The dirty_check_o2 unit uses SimBufferCache with page-aligned resources and
only tests ImageDirtyTracker's epoch map,not real TextureCache refresh paths.
scripts/t8b_build_dirty_check.py:99-108 recompiles the native backend and links
previous PC cache objects;the two PC replays do not execute the modified
Switch BufferCache/TextureCache overlay. Their pass cannot close B1/B2.
Existing dirty archive:2210ba35f494996143d4d148e82c6b77e217476b1908f0997754b629c69a6b25.
The O2 base has a separate acceptance in e1-o2-review-20261124.md.
