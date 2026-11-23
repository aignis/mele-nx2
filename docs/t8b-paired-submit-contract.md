# T8b: paired DCB/CCB submit contract for the E3 adapter

This contract applies to the six existing `lift_vc_*` C symbols; no symbol or struct layout changes.

* `lift_vc_submit_gfx` receives two vectors with equal counts. Index `i` in each vector is one original GNM DCB/CCB pair; the bridge appends pairs in original submit and index order and never compacts either vector independently.
* Each DCB is nonempty (`guest_addr != 0`, `words != NULL`, `dwords > 0`). An absent or zero-length CCB is represented canonically as `{0, NULL, 0}`, retaining its index. A call with zero pairs is valid and still may present a frame; the adapter must not invent a Liverpool submit for it.
* Guest DCB address and size arrays are required even when count is zero, matching the f952 GNM validation. A missing CCB address or size array is treated as an empty CCB at each index only when the effective size is zero. An absent CCB address with a nonzero size is invalid. A DCB hole, including a pair whose DCB and CCB are both empty, is invalid and is not forwarded.
* The bridge rejects invalid ranges, missing required arrays, non-four-byte sizes, lengths above `0x3ffffc`, more than 16 pairs per GNM call, more than 256 pairs per frame, or more than 16 MiB of copied commands per frame. It logs `LIFT_VC_CAPTURE_INVALID` or `LIFT_VC_SUBMIT_INVALID` and drops the affected frame. It does not change the original guest HLE return value. The alignment rejection is stricter than the f952 code, which shifts byte sizes down by two.
* `words` points to the bridge-owned immutable copy and is valid only until `lift_vc_submit_gfx` returns. f952 `Liverpool::SubmitGfx` schedules a task, and only conditionally copies buffers. The E3 adapter must retain/copy commands or ensure their consumption before returning; merely calling `SubmitGfx` and returning does not establish safe lifetime. This has not yet been tested with the real backend.
* `register_buffers` and `invalidate_memory` may execute on the producer while the command processor runs; the backend must synchronize its state. Registration arrays and attributes are borrowed for the call. The queue accepts at most two frames including the one being processed; on saturation the incoming frame is dropped with a visible diagnostic, never partially compacted.

Examples (`D` = nonempty DCB, `C` = nonempty CCB, `-` = canonical empty span):

| Guest pairs | ABI DCB | ABI CCB | Outcome |
|---|---|---|---|
| `(D0,-), (D1,C1), (D2,-)` | `[D0,D1,D2]` | `[-,C1,-]` | valid, three pairs |
| `(D0,C0), (D1,C1)` | `[D0,D1]` | `[C0,C1]` | valid, two pairs |
| `(D0,-), (-,C1), (D2,C2)` | none | none | reject whole frame |
| `(-,-)` | none | none | reject GNM submit |
| zero GNM pairs, required DCB arrays present | `[]` | `[]` | valid empty frame |

Upstream reference: f952 `src/core/libraries/gnmdriver/gnmdriver.cpp`, `sceGnmSubmitCommandBuffersForWorkload`, checks DCB arrays and each DCB length, then calls `SubmitGfx` once per index. `src/video_core/amdgpu/liverpool.cpp`, `Liverpool::SubmitGfx`, shows the conditional copy and queued task. Unit coverage: `tests/e2_videocore_bridge/test_pairs.c`.
