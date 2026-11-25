## T76 provenance correction

The real camera attachment is the JPEG with SHA-256 718ce6b75ac6ec51a7bf4a933d69b736f01fff2016d479c483ce6db9955510b9.
The PNG named provided-09.png below is only the mislabeled PC intermediary,
NOT that attachment. See ../t76_photo/README.md for the actual screen comparison.
The JPEG shows a similar green-block symptom but does not establish the same
frame or console d09-d13 causality. Original photo and derivatives stay outside Git.

# T72: locate the green-block pattern before the final RGB draw

Base 4d323e05. Diagnostic bank only; no renderer production changes and no NRO.
T66 remains paused at b2b3ccca.

## Result

The provided image out/t62-nave-09.png is 1920?1080. Its decoded pixels are
identical to replay 001's first present, not merely visually similar. Its
complete PNG SHA-256 is also identical to T62's 09-001/present-0.png:
a5dd8b564a5f9b980f40c011b270ec99689b2cbd6fa4bb6b5d972c54cece6be3.
It is the same file, so it supplies no independent console oracle.
The supplied file is labeled as 09 evidence; this task does not independently
certify its console-capture provenance. The comparison does not substitute a
different scene or normalize colors.

Four fresh Vulkan runs complete: staged ship/menu and sentinel ship/menu.
The staged 09 bank and sentinel bank retain every presentation byte of the
prior T62 09 ship replay. Menu 1686 is checked against the established PC
rounding tolerance (40 pixels maximum, one channel level); exact differences
are retained in comparisons.json. Thus the readback
probes/drains do not conceal or introduce the observed image pattern in this run.
Vulkan is llvmpipe; hardware Switch ordering/performance is not measured.

Five distributed 8?8 RGB blocks, at (708,64), (1688,192), (88,388), (300,580),
(300,772), are exactly RGBA (0,135,0,255). Their corresponding sampled Y/UV
locations are tracked across the compute stages. The projection used for these
ROIs is explicitly recorded in roi-stage-values.json; it is verified at these
locations, not offered as a general replacement sampler.

## Earliest observations and first explicit zero production

- After d03/d04 and d07/d08, the preceding intermediate Y/UV resources
  0x583a0700/0x5881bf00 contain nonzero chroma near 128 in these blocks.
  For example, (708,64) maps to (Y,U,V)=(30,129,119).
- d09 (hash 53f1d333, shader 0x56e34800) targets Y 0x59906000;
  d10 (hash 931fd64a, shader 0x56e37d00) targets UV 0x59d81800.
  The same blocks are zero after these stages in the normal bank.
- Those zeros must NOT be attributed to stores by d09/d10 merely from an
  after-dispatch dump. A GPU sentinel clear to 17 immediately before each stage
  leaves (17,17,17) throughout all five blocks afterward. These regions are
  not written by d09/d10; other blocks are written. A transient incomplete
  target at this point can be legitimate while later reconstruction is pending.
- d12 (hash 6fda3731, shader 0x56e33900; DCB dword 1607) writes Y,
  and d13 (hash 3216031a, shader 0x56e36e00; DCB dword 1697) writes UV.
  They replace the sentinel with explicit zeros in all 320 tested pixel triples.
  This is the first observed computation that fixes these tested final values
  at zero rather than simply leaving the target's initial bytes untouched.
- d14/d15 and d16/d17 filtering preserves the final zero pattern.
  The final Y allocation is 2880?1632 R8_UINT; UV is 1440?816 R8G8_UINT.
- The only final draw, DCB dword 2265, uses pixel shader 0x56c24200 and
  writes target 0x55c20000. The sampled zero Y/UV blocks arrive here before
  their green RGB appearance. The pattern therefore precedes the presentation
  copy and GPU VideoOut conversion.

This narrows the next inspection to the reconstruction inputs/translation at
d12/d13, including the data produced before them. It does not establish that
their guest shader itself is wrong, nor distinguish incorrect coefficients,
resource interpretation, execution semantics or expected codec behavior without
a correct-plane oracle. No speculative color bias, missing-write fill, per-game
condition, shader-hash patch or sampler change is promoted.

The prior T62 controls already found no ship change from restoring the original
force_general access mask or adding #5092 raw-buffer invalidation. Here the
per-dispatch probes likewise retain the same bad output. This is stronger stage
localization, not a newly validated color fix. PC subgroup/driver behavior must
not be extrapolated to console from the image alone.

## Evidence and reproduction

results/ contains the provided image, actual first-present ship/menu PNGs,
plain grayscale channel-0 plane views, exact five-region values for five stage
pairs and both variants, command logs, identities and checksums.
Heavy complete plane dumps remain under /home/icasula/e3-t72-bank-20261125a.
No grayscale view has automatic contrast, an inferred color matrix or a crop
substituted for the actual RGB output.

The build reuses the exact generated 09 PC sources/objects and link graph
retained by T62 at /home/icasula/e3-t62-bank-20261125c. It recompiles only the
diagnostic rasterizer with the same CI clang++-19/libc++ flags.
The helper explicitly transfers each written image to a download buffer,
uses transfer-to-host synchronization and completes the scheduler before
examining bytes. The sentinel is a diagnostic GPU clear scoped to the two ship destinations,
not a production fix. An initial ordinal-only sentinel also reached a menu
resource; that exploratory run is retained locally as preaddress and excluded
from the final result.

In WSL, create a new absolute directory under /home/icasula, copy the provided
image there as console-09.png, and run:
python3 tests/t72_green_blocks/stages.py /home/icasula/e3-t72-NEW
python3 tests/t72_green_blocks/sentinel.py /home/icasula/e3-t72-NEW
python3 tests/t72_green_blocks/analyze.py /home/icasula/e3-t72-NEW

The analyzer asserts the exact ship/image matches and menu rounding control and all before/after
sentinel observations, and publishes results. No guest execution, controller
input, narrative-screen progression or completed graphics fix is claimed.
