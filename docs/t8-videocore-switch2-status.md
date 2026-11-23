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
