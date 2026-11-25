# T92: full-frame review and original09 command-buffer route

Only method, diagnostic code and numeric results are published. PNG, decoded
RAD bytes and player binaries stay OUTSIDE Git. No QEMU, NRO or production
renderer changes. The original green baseline is the active diagnostic basis.

## Full PNG review

All comparable images are complete1920x1080 frames, without crop, rotation or
photographic correction:

- /home/icasula/e3-t92-bank/png/control-restored.png
- /home/icasula/e3-t92-bank/png/finish.png
- /home/icasula/e3-t92-bank/png/rad-frame2-1920.png

Additional local artifacts:
- /home/icasula/e3-t92-bank/png/control.png (same original control)
- /home/icasula/e3-t92-bank/png/rad-frame2-native.png (2880x1620 native RGB)
- /home/icasula/e3-t92-bank/png/difference-x4.png (full-frame RGB difference)
- /home/icasula/e3-t92-bank/png/control-finish-rad.png (three full-size panels)

The three individual comparable PNGs were visually inspected at full frame.
Geometry and framing align with the RAD movie. The control and Finish both
retain the same gross ship silhouette, green block pattern and finely striped
colored noise over the hull. Neither restores the blue-gray plating, white/cyan
core or correct beam seen in RAD. Changes are mostly chroma/noise, including
magentas and colored specks on the hull, around the core and scattered over
space. The strongest count of changed pixels in the named ROIs is the core
region(960,480)--(1320,940):118130 pixels. Core color remains grossly wrong.

Some dark-space specks become less colored and closer to RAD. Descriptive
RGB mean absolute errors (control ->Finish, eight-bit levels):

| Region | Control | Finish |
|---|---:|---:|
| Whole frame |31.1628|30.8445|
| Upper hull |39.5690|39.3635|
| Hull and masts |55.3010|55.2859|
| Core |82.7136|82.2489|
| Beam |47.7903|47.5122|
| Space upper right |24.1689|23.7229|
| Space bottom left |13.3148|13.0086|

Whole-frame closer/farther pixel counts are167316/162571, with1743713 at
equal distance. In hull/mast regions more changed pixels get farther than
closer even though mean error falls marginally. Green-mask pixels (G>=100,
R<20,B<20) INCREASE from244350 to251309;219576 original green pixels remain
byte-identical. Thus the marginal mean-error reduction is not a restored ship
or an accepted functional improvement. Finish is an intrusive, unstable probe
from T89, not a correction candidate. No consecutive-frame repair or console
improvement is claimed; the original green problem remains the next target.

These RGB metrics are descriptive, not calibrated colorimetric validation.
RAD outputs native RGB, while PC passes through the game's YUV shader and
render-target color path. RAD is resized from2880x1620 to1920x1080 using
bilinear filtering to match framing. No claim of bit-exact RGB conversion or
filter equivalence is made. Complete PNGs, not the small metric improvement,
are the basis for the visual conclusion under decision635.

## Official RAD frame identity

capture_rad.py extends T86's local GL upload observer to save ONLY upload2
outside Git. RAD2026.11 opens the complete T82 asset from its beginning.
At that upload the captured public prefix is2880,1620,399,FrameNum3,
LastFrameNum2,10000000,333333. Its FNV64 is99a9cb80fab255cb, matching T86.
The layout is row length2880, alignment1, no unpack buffer, BGRA/8888_REV;
bytes are converted BGRA ->RGB. The full native PNG and resized PNG derive
from those exact unscaled decoder-output bytes, before display scaling.
No SDK, screenshot, camera image or other movie frame is substituted.

## Original09 route: exact window versus general capability

The frozen09 DispatchDirect route prepares resources with
Rasterizer::BindResources, then EndRendering, Pipeline::BindResources,
CommandBuffer/bindPipeline/dispatch. There is no Finish/Flush/Wait call in
that final prepared-resources-to-dispatch window. EndRendering only closes
rendering. Pipeline::BindResources applies barriers, constants and descriptors;
DescriptorHeap::Commit allocates/recycles pools without submitting through
the scheduler. T89 inserted Finish into this straight-line interval.

Non-submitting trace points observe BOTH current command-buffer handle and
submission tick. For d10, all five points (preparation entry/return,
descriptor binding entry/return, dispatch entry) have the SAME handle and
tick31. The handle alone would be insufficient: a command-buffer handle can
be reused. The diagnostic's existing d12 readbacks provide a positive control:
tick advances35 ->39 despite the handle being reused. route.json records all
90 observations and source hashes. This is an observed frozen-PC replay of09
code, not a new Switch execution or proof about every memory-pressure case.

The original backend DOES have a general implicit-wait path DURING resource
preparation: BindBuffers ->ObtainBuffer/StreamBuffer::Copy/Map ->
WaitPendingOperations ->Scheduler::Wait; Wait can Flush when waiting on the
current tick. Stream-ring wrap can therefore split command buffers while
preparation is in progress. Other download paths also synchronize elsewhere.
It would be incorrect to claim the production renderer can never rotate a
command buffer while preparing a set of resources. That general path is NOT
observed in this d10 fixture and is distinct from the exact post-preparation
Finish inserted by T89. No speculative production fix is made for it.

## Return to the original green input and reproduce

trace_route.py adds ONLY non-submitting handle/tick logging to the T89 queued
reader, with no Finish branch enabled. The fresh return run uses q:10,0,0,0.
The entire final RGBA equals T77 byte for byte, SHA256
 e222d89381b99468ba5b3cf91dae5b9dd617bb0e57d3fcb64db44c01c990a881.
Its PNG is control-restored.png above. This is the continued baseline; Finish
remains a discarded diagnostic perturbation, with its T89 faults documented.

Requires retained T77/T89 graphs/fixtures and T86 local official player,
clang++19/libc++, lavapipe, Xvfb and the local Pillow dependency directory.
Use an external ext4 BANK directory:

    python3 capture_rad.py /home/icasula/BANK
    python3 trace_route.py /home/icasula/BANK
    python3 ../t89_readback/run.py /home/icasula/BANK q:10,0,0,0
    python3 audit.py /home/icasula/BANK /home/icasula/BANK/run-q-10-0-0-0-0 /home/icasula/RESULTS
    env LD_LIBRARY_PATH=/home/icasula/e3-t76-photo-20261125/deps/usr/lib/x86_64-linux-gnu python3 compare.py /home/icasula/BANK /home/icasula/RESULTS

The retained run's actual directory is
/home/icasula/e3-t92-bank/run-q-10-0-0-0-1 (the earlier trace lacked tick
logging). compare.py uses the existing selected T89 control/Finish PNGs;
audit.py copies the newly restored control. Hashes and dimensions of every
local PNG are published, not their image contents. A preliminary synchronous
before-d10 image read perturbs scheduling; the final observer queues copies
and reads them after the existing post-dispatch wait, as proven in T89.
