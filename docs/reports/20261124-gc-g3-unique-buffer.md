# Host GC G3: UniqueBuffer/Buffer move and RAII

Base: 3c5da759 (`origin/e3/t8b-gc-g1-g2-g5` / `origin/e3/t8b-gc-r1-host-20261124`), new branch
`origin/e3/t8b-gc-g3-g4`. Scope is G3 only from
docs/reviews/20261124-multicore-gc-review.md §2.3; G4 (CreateBuffer/OnSubmit OOM recovery) is
explicitly deferred to the next step.

## What changed

New overlay `scripts/t8_gc_g3_overlay.py`, wired into `scripts/t8_prepare_overlay.py` after the
G1/G2 overlay. It edits only the active branch of the already switch-wrapped
`video_core/buffer_cache/buffer.h` and `buffer.cpp` (the `#else` pristine fallback is untouched):

- `UniqueBuffer` move-ctor and move-assign are `noexcept` and transfer all five fields
  (`device`, `allocator`, `allocation`, `buffer`, `bda_addr`), leaving the source with null
  handles and `bda_addr = 0`. Move-assign checks self-move and calls `reset()` on the target
  first, so an occupied target frees its old resource exactly once.
- `UniqueBuffer::reset() noexcept` destroys the owned buffer exactly once if `buffer` is
  non-null, then clears all five fields. `~UniqueBuffer()` delegates to `reset()`.
- `UniqueBuffer::Create` now returns `VkResult` (was `void` + `ASSERT_MSG`). It uses local
  handles initialized to null, and publishes ownership (`buffer`/`allocation`/`bda_addr`) only
  after `VK_SUCCESS`. A failed BDA query destroys the fresh allocation and returns
  `VK_ERROR_UNKNOWN`; a failed `vmaCreateBuffer` returns the raw `VkResult` and leaves the
  object empty, so no usable buffer with a null handle is ever produced.
- `Buffer` declares its own `noexcept` move-ctor/move-assign (out-of-line in buffer.cpp) that
  transfer every member and empty `mapped_data` in the source.

### G4 hook point (documented, not wired yet)

On the `vmaCreateBuffer` failure path of `UniqueBuffer::Create`, `buffer_ci_unsafe` (the
`VkBufferCreateInfo`), `alloc_ci` (the `VmaAllocationCreateInfo`) and `result` (the `VkResult`)
remain in scope. That is the exact point where the later composition will invoke
`t8_oom_report(allocator, &buffer_ci_unsafe, &alloc_ci, result)` (from 053c7d1f), instead of the
`ASSERT_MSG(result == VK_SUCCESS, ...)` that G3 replaces. The `Buffer` constructor checks the
`VkResult` and returns early on failure, leaving the object empty; G4 will turn that early
return into OOM propagation through `CreateBuffer`/`OnSubmit`.

## Test (PC, real VMA + validation + BDA)

`tests/t8_gc_g3_unique_buffer.cpp`, built and run by `scripts/t8_gc_g3_test.py` (same overlay +
include-closure + archive-replacement pipeline as the G1/G2 host recipe, with the G3 test main
instead of the replay main). It creates a real `Vulkan::Instance` (window, physical device 0)
plus `Vulkan::Scheduler` under xvfb, and runs with `VK_LAYER_KHRONOS_validation`:

- UniqueBuffer: three real VMA buffers; move-ctor, move-assign onto an occupied target,
  self-move, empty source, and destruction counts. `vmaCalculateStatistics` allocationCount
  goes baseline -> +3 -> baseline, and every `bda_addr` equals `vkGetBufferDeviceAddress`
  independently queried through the device.
- Buffer: host-visible Download buffers; move-ctor and move-assign transfer the handle and
  `mapped_data`, and the source `mapped_data` becomes empty; self-move keeps the target intact.
- SlotVector growth: inserts 2050 host-visible buffers; the 2049th insert exhausts the initial
  2048-slot capacity and triggers `Reserve(4096)`, which move-constructs every live buffer.
  After growth every buffer still has its handle, allocation, device, non-zero BDA matching
  `vkGetBufferDeviceAddress`, and intact mapped content.
- Zero new Vulkan validation errors (the pre-existing device-creation `VUID-VkDeviceCreateInfo-pNext-pNext` is the only one observed and is excluded).

## Results

PASS. The test binary (SHA256 e4263613…ede5) runs under xvfb with VK_LAYER_KHRONOS_validation: rc=0, `T8_G3_PASS`, no assert at teardown. 203 closure objects rebuilt (including the 19 sirit members) and `libsirit.a` replaced; `unselected_layout_consumers=[]`. The only validation VUID is `VUID-VkDeviceCreateInfo-pNext-pNext` (3 mentions of the pre-existing device-creation beta-struct warning, also present in the G1/G2 control); zero new VUIDs and zero buffer-related validation errors. Evidence: `/home/icasula/e3-gc-g3-test-20261124-1600` (run/final-run.log SHA256 5e7f2243…32d0).

Reproduce with `T8_BUILD_JOBS=2 python3 scripts/t8_gc_g3_test.py <fresh-ext4-dir>`.
