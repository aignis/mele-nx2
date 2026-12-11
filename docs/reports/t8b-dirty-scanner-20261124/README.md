# T8b Isolated XXH3 Dirty Scanner Prototype (2026-11-24)

Base branch: `origin/e3/t8b-drain-completion` (`6e3ed8d2fc7bc2f74eb3f1a661353d37661b4d89`), isolated from persistent pipeline cache (`2a9b8876`).
Build directory (WSL ext4): `~/e3-t8b-dirty-scanner-v10-20261124`.

## Design Summary (Investigador + E1 R1-R4)

- Exclusive `GpuCommandProcessor` thread state (`VideoCore::DirtyScanner` in `renderer/switch_videocore/include/t8_dirty_scanner.h`): 2-level lazy 4 KiB page shadow `{hash, gen, state in {NEVER, KNOWN}}`, local `g_gen` and `last_ext`, zero internal lock, thread-ID assertions on `Scan`, `OnUploadStaged` (`UploadCopies`), `AdvanceGen`, and `ApplyUnmapReset`.
- Cross-thread notifications via `std::atomic<u64> g_ext_epoch` (`fetch_add(release)` / `load(acquire)` at start of `Scan` -> `++g_gen`) and pending unmap queue drained at start of `Scan` (resetting unmapped pages to `NEVER`).
- Construction order in `Vulkan::Rasterizer`: `dirty_scanner` declared before `page_manager`, `buffer_cache`, and `texture_cache`; never disabled.
- `g_gen++` exclusively in `Liverpool` (GPU thread): entry of `ProcessGraphics` / `ProcessCompute`, after every `WAIT_REG_MEM` evaluation (gfx/compute, satisfied immediately or after yield), after every `ProcessGraphics`/`ProcessCompute` coroutine resume (`YIELD_GFX`/`YIELD_ASC`), and in `COND_EXEC` (reads guest). `lift_pm4_resume` untouched.
- Hooks:
  - First statement of `BufferCache::SynchronizeBuffer` (before `ForEachUploadRange`, R1).
  - In `BufferCache::UploadCopies` (both staging and temp_buffer branches), after `CopySparseMemory`: checks `t8_upload_unscanned` and updates ONLY `shadow[p].hash = XXH3_64bits(staging_page)` without touching `gen` (R3b).
  - First statement of `TextureCache::RefreshImage` before line 702 early return over the full range with no budget/cap (R2).
  - `TextureCache::mutex` changed to `std::recursive_mutex` (R1).
  - `backend.cpp::output_buffer` dispatches `FindImage`/`UpdateImage`/`prepare_output`/blit/flush onto `GpuCommandProcessor` via `SendCommand<true>` so `Scan` always executes on the GPU thread.
  - Never touches GPU bits, `gpu_modified_ranges`, or `mip_hashes`; never updates shadow from GPU writes.

## Verification

1. Real-overlay regressions (`run-regressions.log`, clean PC cache, no-op `PageManager` with zero mprotect traps, timeout 120s):
   - B1 cases 1-2: PASS
   - B2 case 1: PASS
   - R1 (`UpdateImage` over cached CPU-mutated buffer, no deadlock): PASS
   - R2 (clean texture mutated in 1 texel): PASS
   - R3a (`dma1 -> WAIT_REG_MEM -> CPU write P & label -> dma2` in same DCB + already-satisfied label variant): PASS
   - R3b (hook writes B after `CopySparseMemory(A)`: `shadow == hash(staging A) != hash(guest B)`, same `gen` skips `+1`, after `gen` advance reuploads B): PASS
   - R4 (buffer change marks `CpuDirty` on overlapping image): PASS
   - `IsMapped` false (`t8_scan_unmapped` increments, shadow/gen untouched): PASS
   - Same generation (1 hash, 2nd scan skips): PASS
   - Unmap/remap (cross-thread `UnmapMemory` queued -> reset to `NEVER` -> re-invalidates even with identical bytes): PASS
   - Same-4 KiB-page clobber parity (`ReadbacksMode::Disabled`): PASS
   - All positive tests: `t8_scan_unmapped=0`, `t8_never_gpu_modified=0`, `t8_upload_unscanned=0`.

2. Real multi-frame Bink Normandy replay (`flip_001`..`flip_004` from `out/jobdump/run-20261122-movie`, single session, NO `lift_vc_invalidate_memory` between frames, no-op `PageManager`):
   - Frame 1 (`flip_001`): `bytes_hashed=185053184`, `invalidations=14719`, `gen_skips=12237`, anomalies `0/0/0`; bit-for-bit identical (`0` diff pixels) to pure upstream f952 `flip_001`.
   - Frame 2 (`flip_002`, 614 changed 4 KiB pages): `bytes_hashed=100245504`, `invalidations=5797`, `gen_skips=8160`, anomalies `0/0/0`; `952722` pixels changed vs Frame 1.
   - Frame 3 (`flip_003`, 1856 changed 4 KiB pages): `bytes_hashed=82976768`, `invalidations=120`, `gen_skips=8159`, anomalies `0/0/0`; `938073` pixels changed vs Frame 2.
   - Frame 4 (`flip_004`, 284 changed 4 KiB pages): `bytes_hashed=82984960`, `invalidations=119`, `gen_skips=8159`, anomalies `0/0/0`; `863464` pixels changed vs Frame 3.
   - Important finding for #498: green Y=0 blocks in `flip_001`..`flip_004` are ALREADY bit-for-bit identical in pure upstream f952 `flip_001` (`BINK_FRAME1_VS_UPSTREAM bit_exact=True`), confirming they stem from a separate compute/alias/detiler bug in upstream f952 rather than stale CPU buffers; the DirtyScanner cleanly propagates dynamic CPU updates across frames 2-4 without stale-buffer freezes or anomalies.

3. Switch 2 library (`dist/libshadps4_videocore_sw2.a`):
   - Flags: `-O2 -mno-outline-atomics -mtp=soft` (no test hooks).
   - Size: `154,997,710` B.
   - SHA-256: `3700891d6227f98fa48b4e38c647e3928c6c8f8e0cbe3bc27a4153ff9abbee8a`.
   - Members: `185` (10 updated over accepted O2 `9bf40f05...`).
   - Whole-archive link: PASS (`0` undefined symbols).
   - TLS/ISA audit (`llvm-objdump-19`): `0` `MRS TPIDR_EL0`, `0` forbidden instructions.

## Known Limits

1. Same-4 KiB-page clobber: when a GPU-only resource A and a CPU-written resource B share the same 4 KiB page, invalidating that page re-uploads the full 4 KiB page from guest RAM and overwrites GPU-only A. This matches upstream `GpuReadbacksMode::Disabled` page-level invalidation semantics.
2. Image ABA window: if guest bytes on a page change from `X -> Y -> X` between two scans of a texture (with no intervening scan while `Y` was present), XXH3 sees `hash(X) == shadow.hash` and does not re-upload; for Bink and dynamic streaming buffers where each frame writes new data or advances across flips, the scan catches every live change.
3. Initial `GpuModified` on brand-new `CpuDirty` images: upstream `FindTexture(Storage)`, `FindRenderTarget`, and `FindDepthTarget` set `ImageFlagBits::GpuModified` before calling `UpdateImage` for the first time; `HasGpuModifiedImageInRegion` excludes images that still have `ImageFlagBits::CpuDirty` set so that pre-upload flag does not trigger false positives on `t8_never_gpu_modified`.
