# T76: actual camera-photo provenance and spatial comparison

The real attachment is outside Git:
 /mnt/c/Users/halco/AppData/Local/RelevoHost/data/uploads/617005C5-16A7-4157-A62C-274C29D9E603/1795588966862-iphone-1795588963.jpg
Verified SHA-256:
718ce6b75ac6ec51a7bf4a933d69b736f01fff2016d479c483ce6db9955510b9.
The original copy and all photographic derivatives stay outside Git under
/home/icasula/e3-t76-photo-20261125. No original or rectified camera pixels are
published in this commit. Only code, coordinates and aggregate measurements.

## Corrected provenance

T72 compared a mislabeled intermediary out/t62-nave-09.png. That file is exactly
the T62 PC replay PNG; it is NOT this JPEG attachment and is not console evidence.
T72's equality finding remains true for that intermediary only.
The actual JPEG independently shows a physical display with widespread bright
green blocks, blue/purple details, horizontal stripe/moire structure, and HUD
FPS 13.7 / 78.9ms. The photo itself does not independently identify its executable
hash; attribution to the 09 session comes from the supplied task context.

The JPEG is 1536?2048, no EXIF orientation. Its screen is sideways.
Manually estimated active-screen corners are recorded in comparison.json.
We rectify the screen to 1080?1920, then rotate 90 degrees counterclockwise to
1920?1080. These are approximate corners, not feature-based registration.
The original and rectified screen were visually inspected locally.

## Distribution and what it supports

At green dominance G>=40 and G>=1.4*max(R,B,1), the camera screen crop has
85.2% green-dominant samples; replay 001 has 20.3%. Across ratios 1.2/1.4/1.8,
the corresponding baseline figures are 89.3/85.2/75.4% versus 21.6/20.3/17.8%.
These are camera-dependent symptom measurements, not calibrated color values.

The 12?8 occupancy-grid correlation is -0.295/-0.282/-0.254 at those thresholds.
The photo therefore does not supply a corresponding spatial mask for the tested
001 frame at this estimated screen transform. Translating all corners by
+/-12 source pixels preserves the conclusion; complete ranges are published.
This sensitivity check does not cover arbitrary lens distortion or frame changes.
The camera image is much denser and more uniformly green; 001 has larger black
regions and a different arrangement of sparse green blocks. A different movie
frame, prior GPU state, rendering difference, or camera response may contribute.
There is no matched frame identifier or reliable common scene landmark that
makes this an exact-frame comparison.

The positive coincidence is the same broad visual class: green block corruption
of the movie/screen, rather than a simple whole-image tint or an R/B exchange.
It is consistent with inspecting decoded movie planes before final presentation.
It DOES NOT demonstrate that the photograph's blocks have zero Y/UV values,
that they correspond to T72's five PC ROIs, or that d09-d13 are their console cause.

T72's PC evidence remains scoped: d09/d10 leave the tested target blocks
untouched, d12/d13 replace a GPU sentinel by explicit zero Y/UV, and the final
PC draw presents green there. The photograph is compatible with that hypothesis
but cannot confirm or falsify that exact data path without a console .me1cap /
plane readback and a corresponding frame/build identity.
No graphics fix, new NRO, console performance measurement or parity claim.

## Reproduce

Python 3 plus Pillow 10.2.0. Invoke compare.py with original JPEG, T72 actual
001-first-present PNG, and a destination outside Git under /home/icasula.
The script verifies the full JPEG hash before decoding and writes the rectified
photograph ONLY to the external destination. It also writes comparison.json.
The published JSON retains all geometry, threshold and crop choices, 15
measurements and limitations. No independent Vulkan rerun is needed for this
provenance correction; T72's exact readback/control results remain unchanged.
