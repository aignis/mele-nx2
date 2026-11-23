# VideoOut color + synchronous submit + observable invalidation

Current backend.cpp fixes the format gap recorded at ab070088. Production code
chooses the format from the REGISTERED VideoOut attribute, not from a capture name,
address or diagnostic override. A8R8G8B8Srgb -> B8G8R8A8Srgb; A8B8G8R8Srgb ->
R8G8B8A8Srgb. Plain/sRGB A2R10G10B10 is also mapped to its packed Vulkan format;
HDR/PQ and unknown formats fail visibly because they need an explicit color transform.

The GPU raw-copies the render target into a cached optimal image of that declared
format (size-compatible32-bit color copy), then blits THAT image into the swapchain.
No CPU R/B swap or Python correction. The auxiliary image is reused until dimensions
or format change; GPU completion precedes destruction/reallocation. No video_core
or upstream shader source edits, no per-scene behavior and no skipped captured work.

#440: each submitted pair waits for Liverpool CPU command processing, finishes the
rasterizer scheduler and successfully calls vkDeviceWaitIdle under submit_mutex
BEFORE returning to the caller. This device wait is production code, NOT behind the
diagnostic macro. Only lift_vc_present acquires/blits/presents a swapchain image;
submit never flips. Six C ABI symbols/signatures unchanged.

Actual same native binary, both fixtures, Xvfb without GLX, LP_NUM_THREADS=1:
ELFSHA2560921d771569ae807d050a7835018be6f9fe6ad7023f2a263ff9ad6a0aca41b6a.
Both runs exit0, all six real functions exercised,8 successful device-drain traces
per run. Native f952 object inventory reused; only backend/native adapter TUs built.

Direct C++ PNGs of the actual GPU-formatted source image used by blit:
2268: V:\masseffect\me1-sw2\out\e3-t8b-color-20261123\2268\present-1.png
SHA2562d8782db8485beed4af8a2b33ef3c5c9577467d56b53fa04b22386df6de91596
T5 RGB comparison:164 differing pixels,max channel delta10;1920x1080;
1,823,224 nonblack pixels. Full-frame bounding box; not pixel-identical.
1686: V:\masseffect\me1-sw2\out\e3-t8b-color-20261123\1686\present-1.png
SHA2567ba106ccd2b232e78b6e078916b496c781dd19d8c96390fd259350c7ca1a90c9
T5 RGB comparison:21 differing pixels,max delta1,bbox[0,0,12,4);1920x1080;
2,072,198 nonblack pixels. Both reviewed visually: original blue palette/UI/geometry.
Remaining small differences are reported, not attributed to driver or normalized.
PNG uses libpng with the ACTUAL GPU image format; Python only reads/analyzes files.
The old post-hoc diagnostic palette PNG is not used in these acceptance comparisons.

Drain/ownership proof, SAME render in SAME process (no cross-run tolerance):
- Diagnostic T8B_SUBMIT_PROBE=0 snapshots the registered output AFTER the production
  CPU/device drain, before submit returns. This is a GPU readback/copy, not a flip.
- Immediately after return, harness poisons its DCB/CCB vectors and actual guest
  DCB/CCB memory before FIRST present. Both captures have no CCB payload, so the
  real-GPU corruption test covers DCB; nonempty CCB lifetime is covered by the
  earlier mixed-index ASan/UBSan tests, not invented GPU commands.
- submit-0 and present-1 are BIT-IDENTICAL (raw bytes AND encoded PNG) for BOTH
  fixtures. Trace ordering proves the explicit production vkDeviceWaitIdle finishes
  between registration and diagnostic probe, then return,poison,first real present.
- Instrumentation itself performs an additional transfer/wait to save the baseline.
  Thus image equality is supplemental evidence; it must not be described as a
  standalone negative-control test of a backend with the production drain removed.
  The unconditional checked device wait and its ordering are independently explicit.

Observable explicit-invalidation test, again SAME process/render:
- After first present, MemoryManager::TryWriteBacking replaces the registered
  target's physical backing with uniform32-bit0xff404040. This bypasses the virtual
  mprotect path, preventing implicit Linux PageManager invalidation from passing
  the test on behalf of the C ABI hook. Entire target footprint8,355,840 B.
- Negative control calls real invalidate_memory on an UNRELATED DCB region (4 B).
  present-2 remains bit-identical to present-1 despite backing bytes having changed.
- Positive control calls real invalidate_memory on target/range. present-3 changes
  to uniform RGBA[64,64,64,255] for every pixel: CPU dirty tracking,cache refresh,
  GPU re-upload and presentation conversion were observed. Same result both fixtures.
- No raw GPU cache flag was simply fabricated/asserted as a proxy for this effect.

ARM64 gate: real backend compiled with devkitA64; archive packaged from validated
117 f952 objects/support/glslang plus updated backend. Real six-symbol link bank
PASS,nm -u empty. No NRO build/upload/execution. Library259,785,228 B,SHA256
20693095f1ebafa265c2b83dd8a79ad9a869e28f8a8d892e06dd4ee7c54e397e.
V:\masseffect\me1-sw2\out\wt-e3-t8-videocore\dist\libshadps4_videocore_sw2.a
Previous archive preserved at ~/e3-t8b-library-before-videoout-copy-20261123.
ASan/UBSan entry-point regression tests PASS. Standalone accepted NRO unchanged.
These PC controls are not a Switch execution or a live-game integration gate.
The new RGBA mapping is generic code; both existing captures exercise BGRA VideoOut.

Recipe (outputs in ~/ext4; compiler TMPDIR under build root). Preserve/version any
existing color-2268/color-1686 output folders before a new campaign; never overwrite
recorded evidence blindly:
wsl -d Ubuntu -- python3 /mnt/v/masseffect/me1-sw2/out/wt-e3-t8-videocore/tests/t8b_native/build.py
wsl -d Ubuntu -- python3 /mnt/v/masseffect/me1-sw2/out/wt-e3-t8-videocore/tests/t8b_native/run_color.py 2268
wsl -d Ubuntu -- python3 /mnt/v/masseffect/me1-sw2/out/wt-e3-t8-videocore/tests/t8b_native/run_color.py 1686
wsl -d Ubuntu -- python3 /mnt/v/masseffect/me1-sw2/out/wt-e3-t8-videocore/tests/t8b_native/export_color.py
python tests/t8b_native/check_color.py
wsl -d Ubuntu -- python3 /mnt/v/masseffect/me1-sw2/out/wt-e3-t8-videocore/tests/t8b_spans/run.py
ARM reproduction: existing scripts/t8b_build_library.py,t8b_inventory.py,t8b_export.py
(after preserving prior build directory,as documented in t8b-library-firstcut.md).

Evidence: out/e3-t8b-color-20261123/comparison.json,summary.json and
{2268,1686}/{result.json,submit-0.*,present-{1,2,3}.*,stdout.log,stderr.log}.
ARM commands/closure in out/e3-t8b-library-20261123. Original f952 renderer/recompiler
source diff is empty. No integration/me1,NRO or FTP modifications.
