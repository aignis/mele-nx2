# Independent allocator series for candidate 10, 2026-11-24

Partial delivery over [9957a150](https://github.com/aignis/mele-nx2/commit/9957a150db0b154669ceb128f272eafd429af95f). The callback-drain change is preserved. This delivery adds independent allocator observations and their persistent session path. E3 selection/cache/DMA counters are pending an agreed snapshot interface; `selection_available=0` explicitly records that absence. No victim selection is duplicated, no library or NRO is linked, and there is no GPU/console validation in these results.

## Production path and units

`Context` collects after initialization, every 16 successful backend GPU submissions, and after successful shutdown drain before allocator destruction. `gpu_submit` is the backend SubmitGfx counter, not E3's forthcoming OnSubmit counter. Every snapshot has a context generation, sample ID and monotonic nanosecond collection timestamp. The static latest snapshot remains readable after Context destruction. The 5-second session sampler reads it with a single try-lock, formats outside renderer locks and persists through the existing serialized telemetry writer with full write and fsync. A busy memory snapshot is identified as `valid=-2` without waiting.

This is a decimated latest-value series, not a lossless per-submit journal. `skipped`, `repeated` and `reset` describe observations by the formatter; skipped does not certify which records reached storage. Publication drops and collection failures are separate cumulative counters. Collection time has last/total/max nanoseconds. Only successfully published observations reach the reader. The collector performs no formatting, file I/O, or victim traversal; VMA's detailed statistics can take allocator locks, so its actual cost must still be measured on target.

VMA's pinned `VmaStatistics::blockCount` counts live **VkDeviceMemory** objects owned by this allocator, including dedicated blocks. `allocationCount` counts live **VmaAllocation** objects, including pooled suballocations and dedicated allocations. They are separate fields. The physical `maxMemoryAllocationCount` limit is reported alongside the allocator-owned count. Allocations outside this VMA allocator and internal driver objects are outside the count; this is not a device-global census.

Per heap: physical capacity and flags, Vulkan-memory and VMA-object counts, block/allocation bytes, free-range count, and largest available VMA free range in bytes. Heap capacity is not available system budget. The largest VMA free range does not establish the largest allocation the Vulkan driver can satisfy. No fallback budget estimate is substituted for either.

The profile payload buffer grows to 12 KiB (line 12.5 KiB) to fit detailed heap records plus profile/affinity. The independent 256 KiB profile quota, 16 KiB final reserve, 1 MiB audio quota, error markers and serialized sinks retain their previous limits and behavior.

## Reproducible verification

Run from the code worktree:

```
python3 tests/e2_memory_metrics/run.py out/memory-series-independent-20261124-delivery
python3 tests/e2_callback_drain/run.py out/callback-drain-memory-compat-20261124
```

The output directory must not already exist. Exact compiler arguments and return codes are versioned in commands.json, callback-commands.json and drain-compat-commands.json. Pinned input hashes are in dependencies.json. Source hashes were checked against the current files after all tests. Switch object/generated-header hashes are in callback-hashes.json. Build products remain under the named out directories on ext4.

- Real pinned VMA implementation over a fake Vulkan allocation API: 8 pooled objects plus 2 dedicated objects, 3 actual live Vulkan allocations and 10 VMA objects; counts cross-checked against the independent fake Vulkan handle map, including free/destroy. Two heaps and largest free range checked.
- Initial/every-16-submit cadence; 50,000 concurrent publication attempts with coherent fixed-size reads. No GPU reservation or driver involved.
- Real C session writer and production profile formatter: three periodic records plus final, including later sample IDs 3/4 and GPU submissions 32/48, exact build/run/tick identity, fsync and RUN_END. The periodic API is called directly; the Horizon sampler thread is not executed by the host test.
- Host O2 and ASan/UBSan PASS, with both C sources also instrumented. Existing quota, missing destination, write fault, truncation, formatting and integration checks PASS.
- Callback-drain compatibility modes 0..8 and both negative controls PASS. These use the actual generated callback methods and backend drain/shutdown bodies in the host fixture, without a real GPU.
- Five runtime objects plus backend/scheduler compile with devkitA64 O2; ISA audit PASS, 0 MRS TPIDR_EL0. backend/scheduler additionally reject TPIDR2_EL0, GCSPR_EL0, CNTVCT_EL0, AXFLAG and XAFLAG.

## Host cost observations

O2 real-VMA/fake-Vulkan workload: 10,000 detailed queries, 2,689,394 ns total wall time; measured collection sum 2,451,771 ns, maximum 18,344 ns. Four records through collection/format/write/fsync/close: 11,418,116 ns wall time. These use two heaps, ten VMA objects and a temporary host filesystem, not NVK or SD. ASan/UBSan numbers are retained separately in san-run.log. The on-target series reports its own collection cost; SD and production allocator cost remain unmeasured.

## Artifact preservation and remaining work

Existing candidate 09 NRO remains 179,621,944 bytes, SHA-256 `badab208e0747bad5cc281d291350dd6b053b22b03bcf73488933ba0e108f7d3`. Its existing library remains SHA-256 `95376f42a46b9068630e18a283ae27152323340c1fad4d965f6c097431ac6168`. Both were rehashed and left untouched.

Await E3's header/commit defining submit ID, age units/buckets and DMA counter semantics before attaching dry-run eligibility, omitted/released bytes and buffer/texture/DMA usage. This partial observer requires independent review before candidate composition. The SD GC switch in decision #606 is a future composition requirement, not implemented by this metric-only delta.
