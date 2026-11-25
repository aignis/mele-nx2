# Local ME1 shader preparation

Run in Linux. Game containers, inventory, GCN and SPIR-V outputs must stay outside
Git. Only tools, synthetic controls and aggregate evidence are published.

```
cmake -S tools/shader_audit -B /home/icasula/me1-shader-build -G Ninja -DCMAKE_CXX_COMPILER=/usr/lib/llvm-19/bin/clang++
cmake --build /home/icasula/me1-shader-build -j6
python3 -m unittest discover -s tools/shader_audit
python3 tools/shader_audit/offline.py inventory --assets /absolute/ME1/BioGame/CookedOrbis --captures /absolute/out/gnm /absolute/out/jobdump --out /absolute/local-corpus
python3 tools/shader_audit/replay_index.py --inventory /absolute/local-corpus/inventory.json --captures /absolute/out/gnm /absolute/out/jobdump --out /absolute/replay-inventory.json
python3 tools/shader_audit/offline.py batch --corpus /absolute/local-corpus/shaders.bin --inventory /absolute/replay-inventory.json --compiler /home/icasula/me1-shader-build/shader_audit --validator /absolute/spirv-val --out /absolute/local-translation --jobs 4 --batch-size 1000
```

The extractor reuses `extract.py`'s file list and record ABI. `shader_audit.cpp`
uses our vendored shadPS4 translator. It tries 140 synthetic PS input/export
states, keeps the first translated state, uses synthetic fetch/zero resource
memory, and CS workgroup size 1/1/1. These are compile coverage probes, not
recovered game permutations. Every successful module is dumped and validated
with `spirv-val --target-env vulkan1.3`. Validation failures remain visible.
A batch crash/timeout, incomplete result set or missing validated disk-only
witness causes a nonzero exit. For a completed batch, `offline.py report` with
`--inventory --compiler --validator --out` regenerates the validation report
without translating again. Retain batch inputs/results/logs and `batches.json`.

Inventory identity is `(Orbis stage, SHA256(code))`. All file offsets, footer
versions/flags/hashes and source file SHA256s are retained. Multiple footer
hashes for one identical instruction stream are aliases, not new programs.
A footer hash with different content is explicitly counted as a conflict.
Offsets locate programs by the same header-to-binary-info link used by
`gcn_find_binary_info`; arbitrary signature matches are not accepted.
Only the two named uncompressed Orbis shader caches are covered. Material
packages, compressed exports and the whole level/material permutation graph
are outside this coverage claim. The generic package tools considered in
T202 did not establish PS4 support; existing local Orbis extraction is used.

Capture comparison has two separate scopes. `present_in_capture_memory`
compares the entire captured RAM ranges, which often contain the shader cache.
`referenced_in_replay` follows DCB/CCB PM4 and indirect buffers, using conservative
SET_SH_REG program assignments adapted from `framecap_gcn_probe.c`; assignments
without a draw also count. It is not a full PM4 execution engine. Missing memory
and unsupported SH register loads are reported, so reference coverage can be
incomplete. The witness in `summary.json` is absent from capture memory, a
stronger claim independent of PM4 interpretation. Coverage is limited to the
listed capture paths and hashes, not every scene in the game.

## NRO consumption contract

The current NRO uses integrated f952 `video_core`, whereas this PC compile
probe uses the standalone C API translator. Its synthetic SPIR-V and C API
serialized blobs cannot be inserted into the NRO pipeline database. No NRO
integration or rendering equivalence is claimed by these compile tests.

Use the corpus as a local, versioned seed package keyed by ME1 container
SHA256s, extractor schema, shader SHA256/stage/length and Orbis hash aliases.
In `PipelineCache` program lookup, match the actual guest code, never its
address or Orbis hash alone. A known program is an inventory hit even if its
runtime variant is new. Record the actual PM4 runtime state, fetch program,
resource specialization and host shader profile. Do not substitute the
synthetic variant from this audit.

To remove translation from console, run that same f952 video_core translator
on PC with recorded real state and sharps, then write its existing portable
pipeline serialization format. Import through `PipelineCache::WarmUp`, with
the existing compiler/cache version and full host profile checks. Pair stages
and formats/blend/depth/vertex layout from a real draw. Keep Vulkan driver
pipeline blobs separate and device/driver-specific; PC blobs are not NVK blobs.
Unknown or incompatible variants use the existing live path and are recorded
for the next offline batch. This requires an upstream PC corpus adapter; the
current tool does not manufacture the missing runtime state or pipeline keys.

For each build/run session, persist counters: inventory_hit, inventory_miss,
variant_hit, variant_new, cache_rejected (version/profile/content),
translation_attempted/succeeded/failed and translation_us. An event identifies
stage + code SHA256 + Orbis hash + normalized state key + translator/profile
IDs, with the rejection reason. Keep bounded unique events and a dropped-event
counter; store real state/resource snapshots locally when enabled. Flush the
aggregate before shutdown and retain new variants beside the current session.
A hit must mean an exact compatible variant was reused; matching a known code
hash alone increments only inventory_hit. Compare cold and warm same-state
runs and verify both counters and output before enabling offline reuse.
