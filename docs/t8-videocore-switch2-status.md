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
