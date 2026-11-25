# T78: provenance of the three group303 coefficient masks

Frozen renderer baseline: 4d323e05. Parent evidence: 1d392b11.
No production renderer/runtime changes and no NRO.

## Conclusion, per word

All three words are already 00000000 in the original capture:
Y 0x59ff99e8; U 0x5a98901c; V 0x5abf394c.
word-provenance.json gives each exact capture-file offset and every GPU sample.
They remain zero after each of the 18 compute dispatches (54 samples).
No bound writable buffer range covers any of these words. Their actual
coefficient bindings are read-only in d09/d10 and d12/d13.
No observed DMA, EOP, EOS or conservative query target overlaps them.
The six plane images and final render target are separate resources/ranges.

Therefore the observed origin within this replay is the initial captured guest
bytes uploaded by the existing replay main. There is no replay shader writer
to nominate for these three words in the audited routes. Their last writer
before the capture was taken is not observable. This is not a semantic assertion
that the original encoded data should be zero, or that its decoder is correct.

## Original GCN address verification

The diagnostic uses f952's original GcnDecodeContext on GetParams(cs_program).code,
not disassembled translated SPIR-V. Full original instruction traces for all
18 dispatches contain raw instruction words, byte PC, decoded operands and control.
Static decoding continues through conditional branches to S_ENDPGM.
Original code dumps for d09/d10/d12/d13 remain in the external bank, with hashes.
Operand enum labels can have upstream aliases; raw words/control remain authoritative.

The live s12:s13 SRT pointers are 0x4b900290 / 0x4b900310 /
0x4b900380 / 0x4b9003b0 for d09/d10/d12/d13 respectively.
raw-srt.json independently reads those original descriptor bytes from capture.
V# base is 40 bits, as in original resource.h; the high padding byte must not
be added to the guest address.

For d12:
- PC 0xc loads metadata V# into s16:s19 from SRT dword offset4.
- PC 0x8 loads uniforms V# into s20:s23 from offset8.
- The width read is 90; original scalar multiply/add computes 33+90*3=303.
- PC 0x44 loads the coefficient V# from SRT offset0, base0x59ff50c0,
  stride4, 2506140 records; pointer load PC0x50 indexes303.
- Pointer=0x124a. Shift left1/right1 and mask load at PC0x78 retain that
  index: base+4*0x124a=0x59ff99e8. The indexed formatted load uses idxen,
  with no immediate or offen byte adjustment. This agrees with T77.

For d13:
- The same SRT offset0 yields base0x5a984730, stride4,1266840 records.
- Original loads at PC0x6c and0x74 fetch component pointer entries.
- Uniform dword14 supplies the second component's 633420-dword offset.
- The two pointers are both0x123b. The arithmetic/selection before mask load
  PC0xcc gives base+4*0x123b=0x5a98901c and
  base+4*(633420+0x123b)=0x5abf394c.
These agree with the emitted SPIR-V calculation and actual linked bindings.

The original buffer stores in d09/d10 use metadata output descriptors at SRT
offset24/20 (0x59fbf400 and0x59fe31c0); they are not coefficient-stream stores.
d11's buffer output is [0x59fbf400,+220320), also disjoint.
d12/d13 do not contain buffer stores. All other dispatch resources/stores are
retained in the full trace and resources.json. This distinguishes metadata
production from the masks, which T77 had not yet established.

## Validation, scope and next missing evidence

The instrumented Vulkan replay completes both cases. Ship001 retains every
presentation byte. Menu1686 differs in25 pixels at maximum1 channel level,
inside the established40-pixel/1-level PC rounding control.
All final commands exit0. No guest writer runs concurrently in this PC replay.

No first address/word discrepancy has been demonstrated against the independent
original-GCN/SRT/capture check. This closes replay-local provenance only.
The next missing reference is the expected meaning and decoded payload of
group303 in the original encoded movie frame, or a per-lane original-GCN
reference for subsequent coefficient/LDS reconstruction. The initial zero masks
are not evidence that texture writes invented these buffer zeros. They also do
not by themselves prove the later zero Y/UV is the correct codec result.
The camera image remains an unmatched frame and cannot supply those words.

## Reproduce

Run trace.py with a fresh existing external directory under /home/icasula,
then analyze.py with the same directory. Requires the retained T62 immutable
09 PC build graph and ext4 captures. The bank recompiles only its diagnostic
rasterizer with CI clang++-19/libc++ flags; exact commands are published.

Recorded bank: /home/icasula/e3-t78-bank-20261125a.
The GPU probes copy four bytes from the real BufferCache binding, synchronize
transfer->host and finish the scheduler before observing them.
The analyzer reads initial words and raw SRT bytes directly from the capture,
checks histories and write-range exclusions, checks the original address chain
and asserts the visual controls. Heavy code/plane dumps remain outside Git.
Only this task's bank, trace and results are changed.
