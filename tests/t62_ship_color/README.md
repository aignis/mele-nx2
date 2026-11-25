# T62: same-capture ship replay on the 09 video_core

Base 4d323e05; branch e3/t62-ship-color. This delivery changes only the PC bank
and evidence. No renderer fix, NRO or Switch color-parity claim.

The first present of the identified ship capture 001 is reproduced through the
generated 09 PC overlay and real ABI backend. Control: 1686. CI clang++-19/libc++,
Vulkan llvmpipe, fresh processes/caches. PC PageManager is the established no-op
adapter with DirtyScanner enabled, not the console GPU/page-fault implementation.
The original f952 replay binary is reused unchanged; hashes identify both builds.

## Results

All 14 render processes exit 0. Seven ship variants (09, f952, trace, old
force_general mask, raw-write invalidation, and two plane-dump variants) produce
the same 8,294,400 presentation bytes. The menu comparisons differ in 7?26
pixels, at most one channel level, within the established 40-pixel/one-level PC
control tolerance. Those differences do not explain the ship corruption.

09-001.png/f952-001.png and 09-1686.png/f952-1686.png are comparable: same capture,
target, first present, 1920?1080, GPU VideoOut format conversion. No crop,
normalization or other movie scene is substituted. Later presents are
invalidation controls and excluded. Both ship images contain the defect;
neither is a correct-color oracle. Raw presentation is BGRA SRGB format 50;
PNGs use the existing GPU readback implementation.

Capture 001 has 18 compute dispatches and one final draw at DCB dword 2265.
The final pixel shader is 0x56c24200 and output target 0x55c20000.
Final sampled resources: Y 0x59906000 (2880?1632, 4,700,160 bytes) and
UV 0x59d81800 (1440?816?2, 2,350,080 bytes). Binding trace: 30 entries,
16 with force_general=1. The experiment therefore exercises the changed path.
Complete Y/UV readbacks are identical with 09 and f952 masks. Dumping after the
draw also preserves the original presentation bytes. Plane PNGs show bytes as
grayscale without automatic contrast.

All six sampled/produced plane ranges are fully captured and initially zero
in guest memory. The first references are Y 0x56e3ae00 and UV 0x572b6600;
intermediates are 0x583a0700/0x5881bf00. A seed probe changes only the first
two captured reference ranges to 0 or 0x80 before submission. Both match the
baseline output exactly. This does NOT support blaming missing previous-frame
image contents; unused/predicated inputs remain possible.

No first divergent resource relative to a correct upstream image can be
identified: f952 and 09 already agree on the bad image. Missing evidence:
validated same-shot values for final Y 0x59906000 and UV 0x59d81800, or their
producing dispatch outputs, correlated to this capture/build. A correct-color
image of another scene cannot supply those values. No current-upstream full
replay or PS4-correct plane oracle is claimed.

## Upstream review and controlled variants

The existing local upstream ref is pinned in identity.json; no release was
fetched. Relevant exact diffs are retained under results/.

- 965c97c8 (#5047): General storage-image ShaderWrite ordering. Already backported
  in 08/09. Restoring only the old effective non-depth mask changes neither ship
  nor planes. Earlier force_general evidence is retained with its actual limits,
  including the large frame-2 fresh-vs-sequential difference.
- 391430a9 (#4934): removes pitch<width rejection. No invalid-T# rejection appears
  in this ship replay and the final resources are bound. Source review only.
- c8fcf4d7 (#5092): invalidate cached images after all raw buffer writes instead
  of only formatted writes. A PC variant changes only that condition in the 09
  mechanism: ship remains identical, menu stays inside rounding tolerance.
- Later sparse-memory/runtime and shader-resource restructuring is not copied
  wholesale. Source presence alone proves no fix. Prior experimental wave64
  plane results lack a PS4-correct oracle and are not an expected-color reference.

## Reproduction

Inside the task worktree in WSL/ext4, run each script with a new absolute bank
directory under /home/icasula, in this order:
build.py, run.py, trace.py, planes.py, raw_invalidation.py, reference_probe.py,
evidence.py. Scripts are in tests/t62_ship_color/. Dependencies are the retained
f952 build graph, ABI replay main/readback objects and ext4 captures; exact
commands and hashes are published.

Recorded bank: /home/icasula/e3-t62-bank-20261125c.
Initial builds exposed missing telemetry/HUD headers; the final recipe copies
them. The successful backend recompilation/link are documented separately from
the original failed commands. Other consumers compiled successfully in the same
bank. Heavy binaries and raw dumps stay outside Git; exact comparisons, PNGs,
source identities, commands and filtered logs preserve the result.
