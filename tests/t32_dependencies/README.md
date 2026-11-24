# T32: 1686 dependencies and a premature-publication control

This branch starts directly at frozen candidate
`d69cd5b38ac11ad4b2aeb70020bcdecd21c9da38`. It changes no production renderer,
runtime, generated production overlay or Switch artifact. The replay binaries
are **diagnostic builds**, using the frozen generated sources, existing objects
and CI clang-19/libc++ flags. Trace statements and the GPU gate are test-only.
No new NRO or asynchronous runtime candidate is delivered.

The complete captured DCB is 61,456 bytes at `0x40d51000`. The map parses every
packet and records each destination, type and first explicit later CP reader:

- 102 EventWrite packets: 90 have no guest write in the f952 handler (including
  encoded PixelPipeStatControl addresses that this handler ignores). Twelve
  PixelPipeStatDump packets write synthetic occlusion results. Runtime traces
  confirm eight counter pairs: eight bytes at 16-byte strides for each dump.
  No explicit CP reader of those result destinations occurs in this DCB.
- 48 EOS, PsDone/CsDone with SignalFence, store 32-bit value 1 in NOP payloads
  inside the original guest DCB. Each is immediately followed by WAIT_REG_MEM
  reading the same address and testing equality to 1.
- Seven EOP CacheFlushTs/Data32Low packets use the same NOP-label pattern and
  have immediate WAIT_REG_MEM readers. Together there are 55 identified first
  CP readers. The trace confirms all 55 observe 1. This is a statement about
  the CP emulator's reads, not proof of GPU readiness at every internal poll.
- Three further EOP packets have no CP reader in this submission. Performance
  counters go to `0x40131028` and `0x40131030`; the final Data64 frame value
  `0x695` (1685) goes to `0x40131020`. These three destinations are outside the
  captured memory ranges. The capture therefore gives neither their initial
  contents nor the first guest load instruction that consumes them.

The 12 occlusion destinations and three external EOP destinations have unknown
first guest readers. An absence of a CP reader is not evidence of independence.
The initial VideoOut WAIT_REG_MEM at `0x129e7c38` reads the snapshot value zero;
it is distinct from the 55 internally produced labels.

The diagnostic replay instruments real BindResources, buffer/image downloads
and fault-cache updates. For 1686 it records zero shader `uses_dma` cases,
zero guest-writing cache readbacks and zero fault-cache updates. This does not
mean that presentation has no GPU readback: the bank still reads the final
image for its PNG/RGBA output. Inspection of the fault callback's FindBuffer
path shows cache registration/BDA updates; the call alone is not evidence of
a late guest-byte read. No DMA policy change is made from that observation.

A timeline-semaphore gate is submitted immediately before the actual terminal
frame EOP. The last real draw and gate share the scheduler command buffer and
timeline tick, verified in each run. A 64-byte GPU-written marker follows the
real draw and remains zero while that queue submission is held. The frame
label is explicitly reset to zero before replay, using f952's backing-write /
raw-address fallback, so the negative cannot pass on an old label value.

The positive keeps the frozen drain: the producer cannot return while the GPU
is held. At the first permitted post-return observation, the label is `0x695`
and the marker is `0x11223344`. The existing cooperative guest remains stopped
during the HLE call. The observer is an ABI-caller model, not lifted game code;
the original game's first guest instruction remains unknown.

The deliberately broken control suppresses the dependency drain after CP
consumption. The producer returns while the semaphore is still zero, the actual
EOP has already published `0x695`, and the GPU marker is still zero. The detector
reports premature publication and exits 42. The control then releases the gate
and drains before resource destruction. It never generates an NRO.

This demonstrates why removing the final drain while retaining inline EOP
stores is invalid. No safe shortening has been established here. It does not
prove that a future deferred-fence protocol is impossible: such a change would
need timeline-retired publication, explicit handling of CP readers, readbacks,
callback ordering and resource lifetime. The final exported completion remains
a dependency; its first actual guest reader requires a guest load trace, which
is absent from this raw-memory capture. Clearing only the non-writing EventWrite
markers would still leave the final EOP dependency and would not establish a
menu improvement.

Reproduce entirely under WSL ext4:

```
/usr/bin/python3 /home/icasula/e3-t32-menu-dependencies/scripts/t32_dependency_replay.py --output /home/icasula/e3-t32-NEW
/usr/bin/python3 /home/icasula/e3-t32-menu-dependencies/scripts/t32_map_dependencies.py --output /home/icasula/e3-t32-NEW/dependencies.json
```

`--resume` reuses matching diagnostic objects only when the command is unchanged
and its source predates the object; it is intended for the same controlled run
with the frozen include/object inputs. Use a new output directory for an
independent rebuild. Results, command lines, source/binary identities, the full
dependency map and a positive first-present PNG are recorded in `results/`.
Large binaries and RGBA remain under the recorded WSL run directory.
