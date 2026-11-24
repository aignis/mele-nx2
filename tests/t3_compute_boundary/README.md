# Compute startup boundary (NRO 10, base 6c1d9689)

The existing `Compiling compute pipeline 0x932923548f1` log precedes
`std::make_unique<ComputePipeline>`. It is neither a constructor completion nor
an operation return. `t8-upstream.log` has no per-line build/run identity or
`fsync` guarantee; the buffer-fatal/VMA diagnostics do not bracket this call.
The downloaded runs therefore cannot distinguish these endpoints retrospectively.

The standalone overlay adds exactly two synchronous checkpoints, once per process
for the first **new** compilation of this hash, to `sdmc:/me1/t8-fatal.log`:

- `phase=post_announce nonnull=-1`: after the existing log, before construction.
- `phase=get_return nonnull=1`: construction, RegisterPipelineData, counters and
  shader-collection bookkeeping finished; immediately before the existing return.

Both lines contain schema=1, the existing session build/run, call=1 and the hash.
They use `lift_session_append_fatal` (write-all + fsync before returning), not
stdio buffering, a destructor, an exception handler or a periodic sampler.
Missing session identity or failed write/fsync aborts this diagnostic build.
The two lines consume less than 640 bytes of the existing 16 KiB fatal budget.
No marker is emitted for a cache hit, another hash or RefreshComputeKey failure.
The boundary starts **after RefreshComputeKey**; it is not function entry.

Apply AFTER the accepted NRO10 overlay generator, BEFORE compiling the renderer:

```sh
python3 -B scripts/t8_compute_checkpoint_overlay.py --root "$T8_OVERLAY_ROOT"
```

Rebuild `vk_pipeline_cache.cpp`, replace its member in the candidate renderer
archive and follow the usual exact NRO identity/ABI gates. The script rejects
reapplication. It leaves the PC fallback, cache identity and all other generated
sources unchanged. Keeping this as a post-generation step avoids invalidating the
shader cache just to insert a diagnostic. No NRO is built by this test.

## Reading one console run

Use the build ID from the exact uploaded NRO manifest and the run ID from its
RUN_BEGIN, **not** timestamps/order in historical upstream logs. Download that
session's `t8-fatal.log` (plus the usual partial, upstream and dedicated
`t8-buffer-fatal.log` if present). Keep GC in its original effective mode.
Filter complete T8_COMPUTE lines by both IDs and `pipeline=0x932923548f1 call=1`:

- `post_announce` followed by `get_return nonnull=1`: this interval completed.
  Any subsequent stall/failure is beyond this return boundary.
- Only `post_announce`: execution reached the pre-construction boundary and no
  return was persisted. This confines the next investigation to construction,
  registration and the remaining bookkeeping, or journal I/O failure; it does
  **not** distinguish a crash from a hang or prove NVK/OOM/fragmentation.
- Neither mark: this probe did not reach its target (or could not persist it).
  No conclusion about this interval. Check exact instrumented artifact and I/O.
- A lone return, duplicates, mismatched IDs, nonnull=0 or truncated lines make the
  evidence inconsistent/incomplete; do not treat those as successful completion.

This is a single-run localization criterion, not a 09/10 performance comparison.
No exception dump or final 5b flush is required to read a persisted boundary.

## Reproducing the QEMU test

```sh
python3 -B tests/t3_compute_boundary/run.py \
  --output /home/icasula/e1-t3-compute-boundary/out/t3-compute-qemu-final \
  --switch-results /home/icasula/e2-integration-09-b5-2c0-oom/out/candidate10-library/results.json
```

The runner generates the accepted overlay, applies the probe, extracts the actual
GetComputePipeline body and compiles it for AArch64 with the real lift_session.c.
Only Vulkan/pipeline dependencies are replaced by a test seam. It uses
qemu-aarch64-static -L /usr/aarch64-linux-gnu. This does **not** execute NVK,
Horizon or the game's real compute shader, and cannot reproduce the console fault.

Verified: 12/12 PASS: normal return, abrupt constructor and registration exits,
SIGKILL and hang in construction, RefreshComputeKey false, other hash, cache hit,
duplicate call, short write/EINTR, write EIO and fsync EIO. Each normal checkpoint
is synced before constructor entry / before caller resumes; abrupt cases use no
exit cleanup. Full generated Switch TU also compiles using the exact NRO10
receipt flags, with C session symbols and forbidden ISA checked. Commands, per-case
journals/logs, hashes and results are saved in the output directory.
