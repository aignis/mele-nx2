# T88: effective writer of frame2 prediction metadata

Scope: existing original001 capture plus a Vulkan replay, no guest execution
or QEMU reservation used. Only diagnostic code/method/numeric results are
published. No production fix, video, image, raw plane or memory dump.
External working bank: /home/icasula/e3-t88-bank.

## Initial input is not the last effective store

Y neighbor from T87: U16 index4857, guest0x59fc19f2 (block303).
UV neighbor: U16 index1214, guest0x59fe3b3c (block303).
They already contain0xe000 in the initial capture. That observation supplies
an initial INPUT to replay; it does not identify the operation that initialized
or last prepared those words before the snapshot.

The final EFFECTIVE GPU writer before d12/d13 is d11, even though it writes
exactly the same value. Each selected word is covered by ONE observed store:

- Y: original shader0x56e39500, PC0x7a8, BUFFER_STORE_DWORDX4.
  Effective watched dword0x59fc19f0, first dword of this16-byte store;
  watched U16 is its high half. Workgroup(0,0), lane33.
  Previous packed dword0xe000e000, store operand0xe000e000;
  watched halfword0xe000 ->0xe000. Instrumented scalar store site6.
- UV: same shader, PC0x2c0, BUFFER_STORE_DWORDX2.
  Effective watched dword0x59fe3b3c, second dword of this8-byte store;
  watched U16 is its low half. Workgroup(1,0), lane33.
  Previous packed dword0xe000e000, store operand0xe000e000;
  watched halfword0xe000 ->0xe000. Instrumented scalar store site1.

The before/after buffer reads and the write counters distinguish preserving a
word without a store from re-storing it. d09 executes NO store to the selected
Y303 neighbor; d10 executes NO store to UV303. d11 performs both same-value
stores. The underlying prediction payload remains zero in the13 low bits;
d11 did not create a nonzero prediction from these initial inputs.

Control302 uses Y0x59fc19c0 (index4832) and UV0x59fe3b30 (index1208).
d09 PC0x2500 BUFFER_STORE_FORMAT_X, group(32,3), lane0, executes once:
previous0, operand8, stored8. d11 does not store to this Y word.
d10 and d11 execute no store to the watched UV control, which stays0.
Therefore Y control's last observed writer is d09; UV control has only the
initial capture input in these covered routes. Do not label its unchanged0
as an observed shader store. Full per-dispatch histories are in results.json.

All bound writable ranges covering these words are precisely d09/d11 for Y
and d10/d11 for UV (T78 resource audit). d12/d13 are readers of metadata and
have no buffer stores. The chosen original store machine words are re-read
from the original capture, not inferred solely from SPIR-V labels.

## File/instance/frame linkage

The analyzer checks the complete original asset bytes at0x12b109f0 and SHA256
from T82, owner0x129e7e00 -> instance0x12b00a00 -> GPU0x12a73018 and its
back-pointer. FrameNum3/LastFrameNum2 identifies one-based frame2.
GPU ring2 texture-object pairs resolve to Y0x59906000 / UV0x59d81800,
the d09/d10/d12/d13 movie planes and final draw of001.
Metadata addresses are linked by the actual buffer descriptors/resources in
that same captured command stream; no unverified private CPU metadata-member
offset is invented. Captures002--004 co-check the same instance's counters.
The selected initial303 words are0xe000 in001--003 and0 in004, where
LastFrameNum=5. That change demonstrates that later snapshots differ; it is
not a write timestamp, nor proof of the identity of the pre-capture writer.

## Reproduce and confidence boundaries

Requires retained T62/T77 build graph and T78 audit plus original001--004,
CI clang++19/libc++, local spirv-as/spirv-val, Vulkan lavapipe and Xvfb.
Use a fresh EXTERNAL ext4 directory:

    python3 build.py /home/icasula/BANK
    python3 run.py /home/icasula/BANK baseline
    python3 run.py /home/icasula/BANK
    python3 analyze.py /home/icasula/BANK /home/icasula/RESULTS

build.py recompiles only diagnostic rasterizer and shader module loader using
the retained compile/link graph; no shared source or original object is edited.
run.py instruments EVERY metadata buffer store in d09/d10/d11, including all
scalar components of wide stores. It retains the ORIGINAL store and value.
On a matching element index, it atomically counts the execution and records
old value, actual operand, site, element index, workgroup and lane.
Counts are one for the three positive observations, so final record ordering
is unambiguous. Zero-count cases have a positive control in the same bank.

Records reside in a diagnostic tail of the uniform buffer (dwords256--287),
with original readonly decoration removed only for this diagnostic binding.
No watched metadata is poisoned or marked. The tails initially read zero.
For the small uniform buffers the readback uses the ACTUAL bound descriptor:
ObtainBuffer would otherwise make another readonly stream copy and could
incorrectly report no writes. Metadata snapshots use the established cache
path. An explicit shader-write ->transfer-read barrier covers diagnostic
writes before host readback. Original metadata tables before d12/d13 match
T77 byte for byte (146880 and73440 bytes, hashes retained).

The instrumentation and its matched uninstrumented baseline give IDENTICAL
final RGBA. However both expanded-readback executions differ from retained
T77 in336211 pixels, max255, localized first to d10 chroma output in the
checks performed. The expanded diagnostic bank is therefore NOT a visual
regression pass. This limitation is explicit: no graphics correctness or
improvement is claimed. The observed metadata contents, same-value write
operands/counters and controls are the bounded evidence for this task.
Broader readbacks and an attempted descriptor-only alternative were explored;
the latter faulted. Only the final reproducible counter method is delivered.
All failed/experimental logs stay outside Git.

## Exact missing observation before the capture

The initial0xe000 prediction payload's producer is OUTSIDE these snapshots.
Neither the initial arena import nor d11's same-value rewrite identifies it.
A later reserved QEMU run must start observation before the movie decode
initialization, then retain writes through completion of frame2, recording
Bink instance0x12b00a00, FrameNum/LastFrameNum and next-frame file pointer.
For frame2, asset packet starts0x2ade8 and next packet starts0x32c44.

Observe ALL store executions to these aligned guest ranges:
Y neighbor[0x59fc19f0,0x59fc19f4), UV[0x59fe3b3c,0x59fe3b40),
controls[0x59fc19c0,0x59fc19c4) and[0x59fe3b30,0x59fe3b34).
Record sequence number, lifted/native PC and guest-PC mapping, width, previous
bytes, source bytes, new bytes and the Bink frame counters. Include scalar,
SIMD, helper/memcpy and HLE writes; match their spans by overlap.
A value-change watchpoint alone is INSUFFICIENT because same-value stores
are essential here. Use a store-execution trace or access watchpoint with
store filtering, after verifying support in the chosen QEMU/debugger.
Take a checkpoint after allocation/initialization, another just before
frame2 decode and another immediately before its GPU command submission.
This separates allocation/reset, actual frame preparation and the later GPU
stores measured here. No new run or reservation is scheduled by this task.
