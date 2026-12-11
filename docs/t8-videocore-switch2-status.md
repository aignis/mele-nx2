# T8a cross-build checkpoint ? not an NRO candidate

New isolated branch from T5 5d5c640; no integration/me1 modifications or FTP.
Canonical input f952ac205b8b31f52e47c37a15e0b22b9558f2aa, plus the authorized
T5 ElfInfo header hook. T5 upstream and its successful build remain intact.
All compilation under /home/icasula/e3-t8-videocore-20261123, devkitA64 GCC15.2.

Reproduction in WSL:

```
python3 /mnt/v/masseffect/me1-sw2/out/wt-e3-t8-videocore/scripts/t8_cross_preflight.py
python3 /mnt/v/masseffect/me1-sw2/out/wt-e3-t8-videocore/scripts/t8_prepare_overlay.py
python3 /mnt/v/masseffect/me1-sw2/out/wt-e3-t8-videocore/scripts/t8_build_objects.py
```

Preflight: regs/pixel_format/tiling/Rasterizer/TextureCache/Instance accept syntax.
Liverpool PC VideoOut equeue imports Asio and sys/uio.h, unavailable in devkitA64.
Overlay keeps the VideoOut event ABI declarations without the PC event backend.
Switch-only source generation bridges VI creation using VK_NN_vi_surface and
nwindowGetDefault, removes ImGui lifecycle callbacks from Instance/Scheduler/
Swapchain, implements PageManager no-op tracking with an explicit first-use log,
and selects CNTPCT_EL0 in the common clock. SDL compatibility type has only size
and native window state; it imports neither SDL implementation nor libnx types.
Linux bodies remain in #else; no GCN transformation algorithms changed.

First object build: 33 video_core +64 shader_recompiler +20 sirit units.
22 failures: three VI compatibility-header errors, eighteen missing sirit src
include paths, and FlattenExtendedUserdataPass importing Xbyak/sys/mman.h.
Second pass after fixes compiles all21 non-SRT failures; no repeated failed TU
remains other than the intentionally NOT retried SRT pass. 116/117 objects pass.
The first per-TU logs for retried sources were replaced by retry logs; both exact
command/result records remain. No linking, static library delivery, or NRO gate.

Blocking architecture evidence:
- shader_recompiler/ir/passes/flatten_extended_userdata_pass.cpp unconditionally
  imports Xbyak; its ARM64 body (lines310-328) aborts in both RegisterWalkerCode
  and FlattenExtendedUserdataPass. Merely hiding x86 includes would compile a
  guaranteed failing shader runtime, not a functional port.
- The earlier f952_inline_srt_portable.py preserves inline flattening but throws
  for any indirect SRT root; it is not evidence for generic full-frame replay.
- A generic portable SRT tree walker must preserve PassInfo/GVN/ReadConst offset
  assignment and implement guest pointer reads without x86 JIT/page faults.
  This CPU compiler portability work is additional to the three host bridges.

Still unimplemented (do not assume complete from object compilation):
guest arena and Memory shim; classification/translation of all guest dereferences;
ElfInfo/settings/kernel clock stubs and common symbol closure; deterministic sirit
and ordered SPIR-V emission from #407; glslang target library closure; standalone
main, VI presentation/readback, SD report/hash/fsync, libgcc adjustment and NRO
checks. Pointer-cast inventory has130 hits including valid HOST casts: replacing
all casts globally would corrupt host pointers and cannot be used as a shortcut.
No console or QEMU result, no check_nro PASS, and no Pending upload candidate.
Local evidence out/e3-t8-videocore-20261123, summary.json, source-manifest.json,
object-results/retry-results, generated Switch patch and SRT compiler log.


## Independent host bridges checkpoint

Implemented versioned renderer/switch_videocore sources: arena helper and minimal
MemoryManager (including reverse host->guest translation for ShaderParams::Base
and inline constant-buffer fixups), conservative settings, debug sink, real
ElfInfo replay hook initialized with original T5 metadata, non-Neo/kernel clock
stubs (CNTPCT counter/CNTFRQ frequency), standalone main and SD readback path.
Map ranges match T5/f952:64KiB rounding and4MiB managed minimum; the captured
prefix is preserved in arena but excluded from Core mapping queries. Sparse
reads zero unmapped regions, page padding starts at zero, null pointer casts
remain null. Captured raw ranges and GPU-visible mapped ranges are distinct.
Direct PM4 WRITE_DATA and EOS/EOP CPU writes explicitly invalidate caches;
this is frozen replay, not proof of live CPU cache coherence or all PM4 paths.
Other guest pointers were classified separately from host command/mapped pointers.
This remains a static adaptation, not an executed nonidentity GPU replay.

#407 adaptation: ordered sirit sets and sequenced SPIR-V buffer-offset ID
allocation. f952 lacks the later buffer-size expression in E2's vendored tree;
that nonexistent path is not added. Byte parity of this T8 snapshot remains
unmeasured, pending the full portable SRT design and parity gate.

116 non-SRT renderer/recompiler/sirit units passed with __SWITCH2__ after the
bridge interfaces were fixed. A final ShaderParams::Base/mapping-bounds update
requires a fresh full build before linking; the final main/platform/IO/recursive
lock adapter gate passes with that header. glslang target build PASS;21 support
units (spdlog/miniz/spin_lock) pass after excluding Windows-only implementation
files. The project namespace symbol inventory had only FlattenExtendedUserdataPass
and RegisterWalkerCode unresolved, before any real linker invocation. This is
not proof of C/runtime/library closure in a final ELF.

The second broad rebuild accidentally retried the known SRT sys/mman failure;
there were TWO failed attempts of that unit, and no third. SRT is now excluded
by default and requires explicit --with-srt after the Investigador's design.
No abort-only fallback is accepted. No repeated SRT attempt while waiting.

main.cpp compiles: physical device extensions/robustness2 SD log before load,
contiguous capture loading, real InitSequence350 + whole SubmitGfx, TextureCache
readback, SHA256/RGB stats/fsync, VI swapchain blit until Plus, queue serialization
and device-idle/flush/_exit completion. No hardware execution is claimed.

Support and adapter outputs: ~/e3-t8-videocore-20261123/{support,adapter-build,
glslang}; exported command/result/patch evidence:
out/e3-t8-videocore-20261123/independent-bridges.
Final t8_link_nro.py is PREPARED, NOT EXECUTED: it checks renderer object hashes,
links, applies patch_replay_libgcc, creates NACP/NRO, runs check_nro and checks
zero axflag/cntvct. NRO/check_nro/ISA gates remain unrun. No FTP candidate.

## SRT portable and NRO checkpoint (2026-11-23 18:03)

NOT RELEASED: historical PNG hash gate failed twice; stopped for Investigator.
Full C++ SRT DFS/interpreter now compiles in the generated overlay. Analysis IR
is preserved; roots/children use ordered maps, stack depth is bounded at64, guest
reads validate mappings and zero invalid ranges. ReadUdReg/ReadTessConstantBuffer
also translate and validate guest reads. Serialization writes size + opcode vector
instead of copying a struct containing a vector. This format is intentionally
incompatible with stock persisted SRT entries; these runs use fresh cache dirs.
PC retains Xbyak for per-refresh byte comparison; T8_SRT_PORTABLE_ONLY nulls the
persistent walker_func at generation. Counters are diagnostic, not console output.

Switch:117/117 renderer/recompiler/sirit objects PASS, adapter5/5 PASS and support
21/21 PASS; existing cross glslang libraries reused (not rebuilt this checkpoint).
First link lacked common/number_utils.cpp; adding that stock source closes symbols.
Second link PASS, nm -u empty, check_nro PASS and ISA counts all zero:
axflag, xaflag, cntvct_el0, gcspr_el0, tpidr2_el0. patch_replay_libgcc applied.
No Switch execution or nonidentity-address runtime validation is claimed.

Candidate only, NOT ready for FTP:
V:\masseffect\me1-sw2\out\wt-e3-t8-videocore\dist\me1-t8-videocore-replay.nro
17,473,592 bytes
SHA256 eb31624024471fb87f42b947194be419326d8f20df44e51b241ba560948fbc0f
Build original: ~/e3-t8-videocore-20261123/nro/me1-t8-videocore-replay.nro
Input default sdmc:/me1/flip_1686.me1cap; fallback sdmc:/me1/flip_2268.me1cap.
argv[1] overrides it. Capture1686 manifest SHA256:
6062401fa89d769a09d56f332316de177ad32f2fe70891d933de286bc6636809
Capture1686 size1,557,078,040 B; local ~/e3-t5-f952-20261123/capture/generic-flip_1686.me1cap.
SD reports: /me1/t8-videocore.log, /me1/t8-upstream.log,
/me1/t8-readback.txt and /me1/t8-readback.rgba. Plus exit is implemented, untested.

PC diagnostic build recompiled61 consumers of changed SRT layout plus final T5
adapter main, using the final T5 v12 link inventory (not the old v8 executable).
All build operations remain in ~/e3-t8-srt-parity-20261123; canonical T5 unchanged.
First launch stopped before replay because fresh XDG_DATA_HOME parent was absent;
fixed directory setup, preserving failed evidence. No data parity failure there.
1686 compare: exit0,172 SRT calls, max depth1,0 byte differences against Xbyak.
1686 portable-only: walker_func=nullptr, exit0,172 calls,max depth1.
PNG compare SHA c00b28369b3072636d249525179c13a5932e3377194a6ca7c6642dc91f9a5dfe
PNG portable SHA4467e4b6077ec7ac6ea37803ae36cc4f38fda056da449b50720fc2e17e8582c0
Neither equals historical ca4db645...: compare differs in8 pixels, portable in28;
compare vs portable differs in26 pixels within [0,0,13,4). Differences against the
historical image are confined to [0,0,17,7). No cause is established. No masking,
normalization, tolerated comparison, or replacement of the historical gate applied.
No third attempt;2268 remains unrun. Depth>1 is not covered by these frame results.

Evidence: V:\masseffect\me1-sw2\out\e3-t8-srt-20261123\summary.json,
1686-{compare,portable}/{stdout.log,stderr.log,presented.png}, check-nro.log,
instruction-counts.json, patch-libgcc.log. Full build commands/results in ext4.
Independent review should explain the tiny corner differences before permitting
another replay; then finish2268 and both exact historical hashes. No FTP performed.

## Follow-up authorized by orchestrator (18:04)

flip2268 byte-parity replay completed with the same initial diagnostic binary:
275 RefreshFlatBuf calls,0 differing bytes vs Xbyak,max depth1,exit0. Portable-only
also exit0/275 calls/depth1. All447 comparisons across1686+2268 match SRT bytes.
Initial dual output consumed the portable buffer after checking native equality;
it was not a native-only renderer. Dual-vs-portable2268 PNG differs in167 pixels,
max channel delta10, full-frame bounding box.1686 differs in26 pixels,delta1,
box[0,0,13,4). Raw evidence: out/e3-t8-srt-20261123/both-frames-parity.json.
This measures observed rendering differences but does not establish their cause.

Added explicit memcpy of the verified Xbyak result into the consumed output in
the PC-only diagnostic branch, to measure native-result vs portable-result renders
with a single rebuilt binary. No Switch-path behavior changes in this follow-up.
Historical PNG gate is not repeated or relaxed; --skip-historical records that it
was not checked. T8b ABI roadmap: docs/t8b-videocore-abi-roadmap.md.

## Explicit native-result vs portable-result follow-up (18:11)

Rebuilt all61 affected Linux units and main, linked one diagnostic binary:
SHA25685f42c97c3841b46759a77c6aaa347df4355656f547736da069512d53be3a09b.
Default path checks every flattened byte against Xbyak, then explicitly copies
native output into the consumed buffer. Portable-only sets walker_func=nullptr.
All four renders use that exact binary; all exit0. No historical hash gate run.
1686:172 calls,0 byte differences,max depth1. Native vs portable images differ
in3 pixels, bbox[4,4,7,6),max channel delta1.
2268:275 calls,0 byte differences,max depth1. Native vs portable images differ
in132 pixels,bbox[0,0,1920,1080),max channel delta10.
This supports SRT byte parity for these frames, NOT full image identity or proof
of the cause of remaining rendering variability. No depth>1 coverage established.
No further render attempts after completing the four authorized measurements.

Exact PNG hashes and per-run commands/stats:
V:\masseffect\me1-sw2\out\e3-t8-srt-20261123\native-vs-portable.json
V:\masseffect\me1-sw2\out\e3-t8-srt-20261123\native-output-results.json
Logs/images: native-output-{1686,2268}-{compare,portable}/ beneath that directory.
Raw ext4 outputs: ~/e3-t8-srt-parity-20261123/native-output-*.
NRO candidate/hash is unchanged: follow-up change is inside !__SWITCH__ only.
Historical PNG gate remains unresolved pending the Investigator's active review.
