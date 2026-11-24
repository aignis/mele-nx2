# Host GC G4: OOM recovery (partial cut: TryMakeBuffer + prepare guard)

Base: f7ba01ca (`origin/e3/t8b-gc-g3-g4`). This is the first G4 milestone; the OOM
injection harness and backend error propagation are the next step.

## What changed

New overlay `scripts/t8_gc_g4_overlay.py`, wired into `t8_prepare_overlay.py` after G3.

- `TryMakeBuffer(const Instance&, Scheduler&, MemoryUsage, VAddr, vk::BufferUsageFlags, u64,
  std::optional<Buffer>& out)`: resets `out` at entry, builds a Buffer outside
  `SlotVector::insert`, publishes via `out.emplace(std::move(...))` only on success and
  returns `VkResult`. On failure `out` stays empty and it returns
  `VK_ERROR_OUT_OF_DEVICE_MEMORY` (the failure point inside `UniqueBuffer::Create` already
  keeps `buffer_ci_unsafe`/`alloc_ci`/`result` in scope for the `t8_oom_report` hook, G3).
- `BufferCache::CreateBuffer` now constructs via `TryMakeBuffer` and only then
  `slot_buffers.insert(std::move(*new_buffer))`. On failure it rolls back only its own
  resolution's `is_picked` marks and returns `BufferId{}`; it never runs GC.
- `vk_rasterizer.cpp` gains a file-local `prepare_depth` counter and a `ScopedPrepareGuard`
  RAII; `Draw`, `DrawIndirect`, `DispatchDirect` and `DispatchIndirect` instantiate the guard
  after `RENDERER_TRACE` (covering early returns), and `OnSubmit` runs the texture/buffer GC
  only when `prepare_depth == 0` (otherwise logs a warning and skips).

## Test

The G3 host test binary now also covers `TryMakeBuffer` (out reset at entry, populated on
success, handle/BDA valid and matching `vkGetBufferDeviceAddress`). The existing
UniqueBuffer/Buffer move and SlotVector growth tests remain as regression coverage. The build
compiles the full include closure, so the G4 changes to `buffer_cache.cpp` and
`vk_rasterizer.cpp` are compile/link-verified together with the G3 RAII/move changes.

## Results

PASS. The extended test binary (SHA256 7b07033e…64a6) runs under xvfb with VK_LAYER_KHRONOS_validation: `T8_G3_PASS`, rc=0, including the new TryMakeBuffer checks. 203 closure objects rebuilt and the 19 sirit members replaced; `unselected_layout_consumers=[]`. The only validation VUID is the pre-existing `VUID-VkDeviceCreateInfo-pNext-pNext` (device-creation beta struct); zero new VUIDs. Evidence: `/home/icasula/e3-gc-g4-test-20261124-1705` (run.log).

Reproduce with `T8_BUILD_JOBS=2 python3 scripts/t8_gc_g3_test.py <fresh-ext4-dir>`.

## Remaining for the full G4

- `t8_oom_report` wiring in `UniqueBuffer::Create` failure path (Switch) and PC-side error
  propagation to the backend (stop submits, no half-frame retry).
- OOM injection (`VK_ERROR_OUT_OF_DEVICE_MEMORY` at the N-th DeviceLocal creation) with the
  five §2.3 cases and per-step invariants.
