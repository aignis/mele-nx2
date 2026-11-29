# T964 joint graphics library for E2

Source branch is based on T881 / 69987ca3 (72 exact 885e9288). The renderer-only
delta from 72 to 933b9f14 incorporates 73 / 93f02fbd and visible preparation.
No runtime, audio, CPU, Thor or console cache changes are included.

Run `python3 tests/t964/build.py` in WSL/ext4. Prerequisites are the preserved
72 library recipes/tree and T881/T961 deliveries at the paths encoded in the
script. It checks C: >=20 GiB before each compilation and after assembly.
`--plan` only prepares the source tree and dependency plan; `--audit-existing`
verifies identical source-manifest/recipes and reuses the existing compiled objects.

The single effective tree is out/t964/tree. source-tree.json records every file's
SHA256 and repository origin (or inherited exact-72/T881 origin). The tree keeps
all T881 recovery/diagnostic sources and overlays the joint renderer sources.
Diagnostic .cpp runtime includes are normalized to headers inside that tree.
Shared existing headers/layouts in the T881 and T961 effective trees are compared
before assembling; input-source-delta.json records changes and new files.

Dependency comparison against actual T881 replaced-object .d files and original
72 .d files selects seven rebuilds:
- backend.cpp: local startup presentation and progress lifecycle;
- cache_storage.cpp: guarded package reader and true enumeration counters;
- vk_pipeline_cache.cpp: exact offline lookup;
- vk_pipeline_serialization.cpp: native explicit SRT serialization, guarded preload,
  retained Info ownership, outcomes and exception reporting;
- vk_scheduler.cpp: 73's removal of the orphan host scheduler assignment;
- buffer.cpp and t8_diag_switches.cpp: identical diagnostic logic with flat local
  runtime includes instead of dependencies on a different worktree.

The archive starts from the verified T881 library; it does not overlay T961's
whole archive or its individually compiled objects. Seven objects are compiled
with the existing 72 Switch recipes and target flags. 179 remaining members,
including the actual T718 image/texture recovery objects, are byte-identical to
T881. Actual archive members are checked against the new objects or inherited
bytes; member ordering/count and public lift_vc symbols must remain unchanged.
T718 and T881_IMAGE diagnostic markers are checked in the extracted objects.

Deliver out/t964/{libshadps4_videocore_sw2.a,delivery.json,source-tree.json,plan.json}
together with object recipes/dependencies/logs and this source commit. The receipt
pins both original deliveries, the final archive and the source/dependency plan.
Use this complete archive for the final NRO. Do not overlay other backend/cache
or recovery objects afterward. Keep the existing consumer ABI and synchronous
lift_vc_init contract: successful initialization implies final preparation status
has been presented before the guest can run. Runtime 73's optional guest_start
log marker is not required for the graphics barrier; no runtime patch is bundled.

The native package path remains sdmc:/switch/me1-shader-package. Native identity,
profile capabilities, checksums, native serialization versions, SPIR-V and exact
specialization checks are unchanged. Missing/rejected packages fall back to local
keys and then normal translation; vkpc.bin is not a portable shader package.
Preparation discovers entries without a percentage, reports real done/total and
prepared/rejected/failed, and displays complete/partial/no entries/error from the
actual outcomes. Complete describes known entries, not whole-game coverage.
The result remains until first guest display, independent of configurable HUD.

Conforming T881 recovery/diagnostic and T961 state/raster/order evidence is reused;
no full banks or QEMU are repeated. This composition adds dependency/archive
verification and Switch compilation only. Physical startup visibility, first-frame
handoff, recovery and overall behavior need the single final NRO review.
