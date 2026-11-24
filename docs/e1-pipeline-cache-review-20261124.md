# Review of persistent pipeline cache dcf8cb5b

Verdict:NOT ACCEPTED for integration. Revision dcf8cb5b9a185f6541bf8cd511314d6e6e90b7b4
on accepted O2 base32039a12. No implementation changes in this review.

## B1: unbounded disk-controlled allocations

scripts/t8_prepare_overlay.py:239 (LoadVector),:274 (ForEachBlob),:325
(vkpc.bin reader) allocate directly from file size without a format-specific
maximum or aggregate budget. Exception handling in the pipeline callback cannot
protect allocations made by ForEachBlob before entering that callback. A huge
or sparse SD cache file can exhaust memory and cause backend init failure
instead of being discarded. Reject oversize files before allocating;check
integer conversions and short reads on every path.

Minimum regression:place oversized/sparse .key,.meta,.spv,profile.bin and
vkpc.bin at the real read paths,including a large file with a plausible header.
Each must be skipped before proportional allocation and startup must still
compile/replay normally. Test per-file and total preload limits.

## B2: persistence is not a safe replacement

scripts/t8_prepare_overlay.py:220-224 ignores IOFile::Write's returned count,
does not request fsync,and removes the valid destination before rename.
renderer/switch_videocore/abi/backend.cpp:252-256 checks fwrite/fflush/fsync
but ignores fclose failure and also removes the valid destination first.
Failure or interruption can lose the last good cache or publish a short one.
A .tmp suffix alone does not make these operations atomic or durable.

Minimum regressions:inject partial write,fflush/fsync/fclose failure,ENOSPC
and rename failure for both serialized entries and vkpc.bin. The old good
file must remain intact on every failed replacement;startup must ignore temp
files and regenerate missing/bad entries without a graphics-init failure.
Implement the replacement using semantics actually supported on SD rather
than assuming remove+rename is an atomic replacement.

## B3: no recompilation build identity for serialized shaders

scripts/t8_prepare_overlay.py:196 uses CacheDir/GameSerial for keys/meta/SPIR-V.
The unchanged vk_pipeline_serialization.cpp loader checks Shader::Profile and
format versions3;that profile contains GPU feature flags,not the recompilator
build/source/options identity. Cached SPIR-V is named from guest program hash
and permutation index. Changing compiler fixes while retaining guest shaders
and profile can therefore reuse old translated code. The portable SRT format
also needs explicit ABI/version identity distinct from the upstream walker.
The vendor/device/pipelineCacheUUID validation in the vkpc reader is correct,
but applies only to vkpc.bin and cannot invalidate the serialized shader set.

Minimum regression:populate on buildA;simulate a compiler/SRT-ABI/options
identity change with the same guest shader/profile. BuildB must not preloadA's
key/meta/SPIR-V and must regenerate them. Check mismatched vendor/device/UUID
separately,as well as distinct shader/permutation identities.

## Confirmed good properties and existing test limits

Independently matched185 archive member hashes to provenance.json and four
changed members to their fresh objects:backend,cache_storage,vk_pipeline_cache,
vk_pipeline_serialization. platform.o is unchanged. Output SHA256:
f6ce1d26e4ecb8e2e582b9e38e797ce342a17b55cbf57e0bd55e87f600a9a144.
BufferCache/TextureCache are byte-identical to accepted O2;no dirty-check header
or epoch/tracker hooks. Portable SRT Serialize/Deserialize bodies match O2.
Existing cache-mode-test rerun PASS without the env override. Logs confirm
0/45/44 pipelines preloaded across cold/warm/poison boots. Poison covers only
an invalid Vulkan header and a3-byte key;it does not close B1/B2/B3.
Review artifacts:/home/icasula/e3-t8b-pipeline-cache-o2-v2-20261124.
No integration,NRO,FTP,long benchmark or implementation changes.
