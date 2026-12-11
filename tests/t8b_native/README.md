Current recipe and corrected backend validation: [COLOR_DRAIN.md](COLOR_DRAIN.md).
The following is the historical ab070088 run3 checkpoint; its reported format gap
is now fixed and its old helper PNGs are not used for current acceptance.

# Native execution of the six real T8b ABI functions

PASS for execution, with an observed presentation-format defect (below). This
executes the SAME backend.cpp that builds the ARM64 archive, using conditional
platform code; no mock ABI functions or GPU/context doubles in this replay.
All upstream video_core/recompiler objects come from the existing f952 T5 build.
Only backend.cpp,native main.cpp and readback.cpp are compiled and relinked against
that inventory. No broad emulator/platform closure or upstream source patch added.

PC platform responsibilities: caller owns a real WindowSDL and initializes real
ELF/SFO metadata before window creation (as T5 requires). MemoryManager maps the
captured original guest addresses; backend checks real mappings. Guest base must
be null in identity-address PC mode. Switch keeps its existing arena/window and
metadata initialization. Six C signatures and synchronous per-pair drain unchanged.
The private C++ readback helper is enabled ONLY by T8B_NATIVE_DIAGNOSTICS.
Native f952 uses its stock Xbyak SRT walker; ARM portable parity was validated in
#435 and is not re-proven by this different platform execution.

Executed run3: exit0, binarySHA256
114784f76e7e34b08e8d82c5b374e9a77adad28f0a3609ca5afeaf2c5df3f13c
Uses Xvfb -extension GLX,LP_NUM_THREADS=1,SDL_VIDEODRIVER=x11,dummy audio. No taskset,
WSL restart,FIFO worker or concurrent guest execution. Whole flip2268 capture is
mapped/uploaded, InitSequence350 submitted during init, complete DCB/CCB spans sent
through real submit_gfx (16,523 DCB dwords,0 CCB) and drained before caller-owned
vectors are released.
All captured resource backing remains alive/immutable until shutdown.

Operation trace (out/e3-t8b-native-20261123/run3/result.json):
init result0 (InitSequence350 complete)
register_buffers result0 (index0,target0x56420000,original VideoOut attributes)
submit_gfx result0 (full capture, synchronous drain)
present result0 (real swapchain Acquire/Blit/Present, no screenshot-only fake)
invalidate_memory returned (0x40d51000,4B of consumed DCB,bytes unchanged)
shutdown returned (GPU drain,device waitIdle,real resource destruction)
No T8B_ERROR or T8B_NATIVE_FAIL in either log. Afterward harness uses _exit(0),as
T5 did,to avoid unrelated SDL/emulator singleton teardown; backend shutdown itself
has already run. Invalidation test does not prove live dirty writes/re-upload.

Readback: real VMA buffer copies the exact image selected for presentation BEFORE
swapchain blit,1920x1080,8,294,400 bytes,storage vk::Format37(RGBA8 UNORM).
PNG reviewed visually: Profile Reconstruction,John/Shepard,complete UI and3D model.
Nonblack RGB pixels1,823,224. Primary raw-storage interpretation:
V:\masseffect\me1-sw2\out\e3-t8b-native-20261123\flip_2268_native_backend.png
SHA256a98bdfbd028e18ff631d5111ba5b97bf20888df364629731837f3736aab643d0
Against historical T5 run16:1,823,006 differing RGB pixels,max channel delta189.
This is NOT attributed to driver variation: red and blue are interpreted differently.

Source explanation: stock Presenter::PrepareFrame chooses GetFrameViewFormat from
VideoOut attributes and obtains an image view with that format. For this capture,
PixelFormat0x80000000(A8R8G8B8Srgb) selects B8G8R8A8Srgb even when storage image is
R8G8B8A8Unorm. Its screenshot conversion decodes raw bytes accordingly. Our backend
currently calls vkCmdBlitImage using storage images directly and never implements
that VideoOut view reinterpretation. Thus real present returns success but has an
OBSERVED FORMAT HANDLING GAP; no claim that its displayed colors match T5.
No video_core patch or per-scene workaround was applied to hide it.

Separate diagnostic PNG of the SAME bytes decoded according to T5's VideoOut rule:
V:\masseffect\me1-sw2\out\e3-t8b-native-20261123\flip_2268_native_videoout.png
SHA256294a49019aaff26995ef060e183b6193febea6b178c1e67629abd9b936fcddd4
Visually matches the T5 palette/layout;111 RGB pixels differ,max delta7,bbox[0,0,20,1080).
This is a protocol-format decode, not image normalization or proof that blit was
fixed. Primary storage PNG and untouched raw bytes are retained separately.
No exact PNG hash equality gate across encoders/drivers is imposed. No causal
attribution for the remaining111 pixels. Full metrics in comparison.json.

Reproduce from PowerShell/WSL (first preserve/version the existing build and
export directories; the recorded run3 must not be overwritten). Compiler TMPDIR
is explicitly under the ext4 build directory:
wsl -d Ubuntu -- python3 /mnt/v/masseffect/me1-sw2/out/wt-e3-t8-videocore/tests/t8b_native/build.py
wsl -d Ubuntu -- python3 /mnt/v/masseffect/me1-sw2/out/wt-e3-t8-videocore/tests/t8b_native/run.py run3
# export.py exports the successful run3 and any preserved preparation attempts.
wsl -d Ubuntu -- python3 /mnt/v/masseffect/me1-sw2/out/wt-e3-t8-videocore/tests/t8b_native/export.py
python tests/t8b_native/compare.py
Compile recipe copies adapter sources into ~/e3-t8b-native-20261123/src, uses T5's
clang++19/libc++19/mold flags and original metadata-fullcap-link-v12 object list.
No libounce/libnx on the native link. Native target: ~/e3-t8b-native-20261123/native-replay.

Evidence: V:\masseffect\me1-sw2\out\e3-t8b-native-20261123 contains source hashes,
commands/compile/link logs,raw target.json/.rgba,all operation logs/results,PNGs and
comparison.json. Summary records the f952 root revision and current upstream status
(including preexisting mesa-kosmickrisp/vulkan-loader submodule heads and authorized
ElfInfo hook). source-status-details.json records both heads and confirms ZERO
video_core/shader_recompiler source changes relative to f952. Accepted standalone SHA remains
 eb31624024471fb87f42b947194be419326d8f20df44e51b241ba560948fbc0f.
No new NRO,FTP,game integration or mutation of the accepted standalone.

Preserved preparation failures: main first missed T5's pm4_alloc_probe include;
first link exposed C/C++ linkage mismatch in the readback helper. Both fixed in
adapter only. run1 asserted GameSerial before metadata; run2 asserted one-shot
InitializeForReplay on duplicate init. SDK initialization ownership was corrected
without modifying ElfInfo/video_core. run3 is the successful full six-operation run.
An ARM64 backend-only compile also passes after platform guards. Making the native
readback optional via its diagnostic macro rebuilt a byte-IDENTICAL tested ELF;
diagnostic-guard-binary-check.json records this,so no replay repetition was needed.

Final full three-TU recipe rebuild (with compiler TMPDIR under ~/ and diagnostic
macro enabled) reproduces the tested ELF byte-for-byte; full-recipe-binary-check.json
records SHA equality. No additional replay was needed after that verification.
