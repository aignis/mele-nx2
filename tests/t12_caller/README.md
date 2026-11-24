# T12: caller after GetComputePipeline, 09 vs 10b

Base: 10b ed660b39. Baseline 09: 5a78fcad. No runtime policy, GC mode,
shader cache identity or guest-address implementation is changed by this delivery.
No NRO is built or deployed. The proposed conversion restoration is a test control.

Console evidence in out/console/run-20261124-10b-t11 identifies build
847cdaa29eb84bf7a1a1039007f73c01, run f3d0563814b31202b88dcc0ae72bed8a:
post_announce and get_return nonnull=1 exist. The latter is immediately before
the callee's return; it does not yet prove that the caller resumed.

The direct caller continues: null check -> GetStage(Compute) -> ExecuteShaderHLE
-> BindResources -> scheduler.EndRendering -> pipeline.BindResources -> Vulkan
bindPipeline/dispatch -> ResetBindings. The indirect caller omits shader HLE.
The actual generated DispatchDirect bodies are identical except for 10's prepare
guard (entered BEFORE the call); the HLE source is identical. The target shader
0x93159b80 differs from the sole HLE copy hash 0xfefebf9f.

The first subsequent top-level caller operation with changed transitive behavior
is Rasterizer::BindResources, not the final Vulkan dispatch. It runs buffer/image
binding and, for DMA, synchronization. On a buffer-cache miss, FindBuffer reaches
10's new CreateBuffer/TryMakeBuffer/request tracing before texture binding. On a
cache hit, that branch is skipped. Thus the first *dynamic* changed instruction
requires resource/cache state that the downloaded console journal does not contain.
No claim is made that texture hashing necessarily precedes buffer creation.

Only one hypothesis is tested: in BindTextures -> TextureCache::FindImage ->
RefreshImage, a MaybeCpuDirty image without CpuDirty needs a small content hash.
The 09 generated source uses T8::GuestCast<u8*>(guest_address); 10b uses
std::bit_cast<u8*>(guest_address). With the Switch arena at a nonzero host base,
the latter dereferences the offset instead of guest_base + offset. Both version
prefixes, through that branch and before num_layers, differ by exactly this line.
This is a verified reachable regression under the fixture state, not proof of the
console crash's image state or root cause. Other pointer losses were not tested.

Reproduce:

```sh
python3 -B tests/t12_caller/run.py \
  --output /home/icasula/e1-t12-caller/out/t12-final \
  --switch-results /home/icasula/e2-integration-09-b5-2c0-oom/out/t7/library/results.json
```

The runner extracts the real generated DispatchDirect and RefreshImage prefix,
uses real XXH3 and lift_session, and compiles AArch64 executables for QEMU. The
Vulkan/descriptor lookup and GuestCast contracts use explicit small seams. The
fixture protects the low guest offset and places identical bytes in a separate
arena. 09 exits 0; 10b receives SIGSEGV (-11); restoring only that conversion in
the 10b test source exits 0. Each also passes an HLE early-return control without
entering resource binding. The caller/callee handoff is tested across two TUs.
There is no NVK, real game shader execution or captured console image state.

The real full pipeline-cache and rasterizer TUs also compile with exact 10b flags;
forbidden-ISA checks pass and both share inline T12Caller::pending storage.
Commands, hashes and per-case journals are in the output; evidence.json records
results. Sources for 09 are the accepted B5 build snapshot named in the 09 library
composition recipe, verified against a fresh generation from 5a78fcad; sources
for 10b are checked against the exact T7 source receipts.

Caller-only persistent probe, applied AFTER the existing T3 probe:

```sh
python3 -B scripts/t12_caller_checkpoint_overlay.py --root "$T8_OVERLAY_ROOT"
```

Rebuild BOTH vk_pipeline_cache.cpp and vk_rasterizer.cpp. The producer only sets
an atomic handoff flag after its existing get_return mark; new persistent records
are exclusively in the caller, using the preopened fsynced t8-fatal.log with
build/run, pipeline hash, caller direct/indirect and result. The official single
synchronous CP executor is required; no TLS or exception handler is used.

For one instrumented console run, filter exact manifest build + RUN_BEGIN run:
caller_return result=1 proves resumption; hle_return result=0 proves direct HLE
fell through; bind_enter followed by bind_return proves binding returned. A
bind_return result=0 is a valid shortcut, not failure. Missing caller_return
leaves epilogue/caller-resumption open. bind_enter alone localizes the remaining
work to BindResources or diagnostic I/O, not uniquely to RefreshImage. Missing
or truncated records cannot establish absence of execution.

Still needed on console: identify that this shader reaches the tested image/flags
and conversion, and compare with the single conversion restored, preserving all
other artifact inputs/GC mode. Until then the fixture's SIGSEGV does not attribute
the observed startup failure, and passing the narrative card/next scene is unproven.
