# T106: graphical candidate over NRO09

Native PC replay built on ext4 with CI clang++19/libc++, original shaders and the09 video_core. No QEMU was used. Production changes are applied by scripts/t106_graphics_overlay.py, called after existing overlay generation. E2 owns NRO composition, check_nro, ISA and console validation; no NRO is claimed here.

## Measured result

The unprobed restored baseline retains raw frame SHA256 e222d89381b99468ba5b3cf91dae5b9dd617bb0e57d3fcb64db44c01c990a881. Final frame2 SHA256 is675c7c44a29ccb8779d709beb8e53a4e11f6b315e26668b04fccce0e914039aa. Full RGB MAE versus official RAD frame2 drops31.16278678 to0.96831260; green-pixel count (G>=100,R<20,B<20) drops244350 to0. Stateful frames2,3,4 MAEs are0.96831260,0.96953366,0.96851611; all have zero green pixels. PNGs remain outside Git under /home/icasula/e3-t106-final/png. Full candidate, RAD comparison pairs and stateful frames are included there. RAD controls are from T103, native2880x1620 uploads2/3/4 with public Bink frame counters.

Menu1686 completes and renders its text and planet. It is NOT pixel-identical to09:1507089 pixels differ, max174; the background now has city lights/detail. Full PNG /home/icasula/e3-t106-final/png/menu1686.png must be included in the single review. Console visual/performance acceptance remains pending.

## First demonstrated differences and general correction

1. d10 binds metadata buffers before preparing textures. Texture preparation merges cached bufferid1 intoid8 and retiresid1 BEFORE dispatch, after copying its contents. Dispatch writes oldid1; d11 readsid8. A queued copy from the actual descriptor proves V302 becomes256 in oldid1 while d11 sees0. Resolve textures for every stage before capturing final buffer descriptors. Descriptor numbers and push offsets are retained. Existing intra-stage buffer rebinding remains in force.
2. A GCN64-thread wave spans multiple host subgroups on lavapipe/NVK. Enable LDS barriers when native64 cannot be requested, retain existing driver policy, and cover multi-wave workgroups as well as64-thread groups. Account for LDS atomics as reads and writes. Keep barriers outside branches recognized as invocation-divergent by the upstream pass. Native wave64 devices retain their existing path unless original driver policy requires barriers.
3. GCN fields can extend past the source register; SPIR-V extraction must stay inside32 bits. Clamp count to32-offset for signed/unsigned extracts. In observed d09, an unchecked count64 at offset14 yielded zero width and an infinite coordinate. This correction alone does not fix sampling.
4. Integer image formats cannot use Vulkan linear filtering. Select point mag/min/mip and disable anisotropy for the sampler's associated Uint/Sint image only. Preserve original sampler behavior for other formats. The global-nearest diagnostic is NOT the production policy.

All four changes are needed for the validated candidate. This is a capability-based fix, without guest addresses, shader hashes, movie names, pixel overrides, CPU decoding, or per-dispatch Finish in production.

## Independent decoder control

build_decoder.py produces a diagnostic FFmpeg KB2j decoder. Its exact2.yuv matches the existing exact2 byte for byte. Frame2 block302 is MOTION, block303 is INTRA,q9. For303, Y predictor104+residual0=104; internal comp1 writes V with1024+0=1024; internal comp2 writes U with1040-5=1035. Remaining U subblocks propagate1035. Do not label internal comp1 asU: this decoder writes dst[2] for comp1 and dst[1] for comp2. Experimental decoder/deblocking limitations from T80 remain.

## Reproduction and scope

build_final.py compiles the production transformations into the existing native replay bank. run_final.py runs cold001/002/003 and1686; cold002/003 do not contain previous GPU history and are not consecutive-frame acceptance. build_stateful.py builds a continuous ABI replay using captures001,002,003: preserves GPU resources across submits, reloads CPU snapshots through backing aliases, invalidates only changed DWORD runs against the preceding captured CPU snapshot. Outputs present0/1/2 correspond to Bink2/3/4. It preserves the same frame2 hash as the single-frame replay. Stateful command/snapshot-poison controls remain active. Source/capture assets, binaries, PNGs and large logs remain external.

Native build bank /home/icasula/e3-t106-final; independent decoder /home/icasula/e3-t106-decoder; stale-handle trace /home/icasula/e3-t106-cache-trace; queued descriptor readback /home/icasula/e3-t106-d10-queued. Diagnostics do not add pre-dispatch waits. Tests/t106_bink_trace/results stores numeric evidence only.

Additional validation: all89 emitted SPIR-V modules from frame2, menu1686 and the continuous run pass spirv-val --target-env vulkan1.3. Fresh overlay generation succeeds; its four changed translation units compile for Switch with devkitA64 atO2. Logs/objects are in /home/icasula/e3-t106-switch. This is a compile check, not a linked or validated NRO. Cache identity now includes the graphics generator and replacement LDS pass, so changing either invalidates previous translations.
