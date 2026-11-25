# T46: CP label/query ownership and completion order

Base: `93cc3eb6`, including the T37 provider and T40 translated-store interface.
Changes are confined to video_core's generated overlay, its build hook and this
bank. No runtime, guest corpus, provider ABI or reservation-table changes.
No NRO, native guest boot or console performance result is delivered.

## Finding and correction

The T37 interval reservation protected readback, but CP labels, query results,
RELEASE_MEM packet stores and several direct CPU fast paths still wrote guest
bytes without it. The isolated guest VMOVUPS from T37, at PC `0x110912`, can own
the overlapping bytes first while these writers bypass that ownership. In the
negative their result is subsequently overwritten and final bytes violate the
agreed serial order. These are real packet/interpreter paths, not model stores.

`t8_cp_guest_write.h` gives each write the same normalized guest byte key as
T37/T40. Switch pointer destinations pass through GuestOffset; PC identity
mappings retain their guest address. One query reservation covers all strided
counter writes, including gaps, so another owner cannot interleave its vector
store between query pairs. Semaphore test/decrement is rechecked as one leased
RMW; a failed check releases ownership before yielding.

The old inline EOS/EOP/RELEASE_MEM publication also preceded the final backend
GPU drain. Under a second guest owner, that allows completion/IRQ observations
before preceding GPU work has completed. Finish now precedes these completion
stores and notifications, and query dumps finish their GPU producer before
publication. RELEASE_MEM GDS copies are followed by the real BufferCache readback
before IRQ. Existing readback processing runs before a label reservation to
avoid nested ownership over an overlapping download.

Reservation release precedes invoking IRQ handlers. Handlers are synchronous
in IrqController::Signal and may themselves acquire a guest reservation; holding
the label reservation through a handler would cause reentrant deadlock. The
required order is data completion -> label copy -> reservation release -> IRQ.
As on hardware, a later independent writer can legitimately change a retired
label before a handler reads it; this change does not promise immutable labels.

These Finish calls are a conservative correctness choice and may increase CP
wait time. No FPS improvement is claimed. A future timeline-publication design
would need its own ownership, reader and callback progress proof.

## Routes covered

`inventory.py` checks 17 route families in both generated Switch and PC paths:

- GFX EOS32, EOP32/64/clock/perf, EOS GDS scalar and strided occlusion results.
- ASC RELEASE_MEM 32/64/clock/perf and GDS-to-guest readback before IRQ.
- GFX/ASC WRITE_DATA, CE DUMP_CONST_RAM, semaphore write/increment/consume,
  ASC read-pointer publication, and BufferCache host-fill/host-copy fallbacks.

RELEASE_MEM embeds its scalar stores in pm4_cmds.h; those are protected as well
as the Liverpool callback lambdas. The EOP/EOS backing alias and raw-address
fallback both remain inside the same reservation. Cache preparation stays outside the lease and now precedes publication. In
particular, the inherited post-store Switch EOP/EOS/WRITE_DATA invalidations are
moved before the CPU store; both PC and Switch use that ordering.
Unsupported packet forms retain upstream rejection/warnings; COPY_DATA remains
unimplemented rather than becoming an invented writer.

The prior 1686 reader map is retained with provenance. Of 160 marked packets,
90 do not write guest memory; the 70 writing packets are 12 occlusion dumps,
48 EOS and 10 EOP. Fifty-five labels have immediate first CP readers; 15 result /
external destinations have no identified first guest instruction in the capture.
The relevant writing routes are now reserved and completion-ordered regardless
of which guest instruction reads them. A real 1686 replay also checks rendering.

## Deferred callbacks and scope boundary

- Buffer/image guest readbacks retain the imported T37 lease and synchronous
  retirement. The old image priority-copy branch is unreachable after sync is
  forced true. No new deferred guest writer is introduced here.
- FaultManager's normal callback registers cache/BDA GPU metadata; it is not a
  guest label store. Deferred slot/image, scratch VMA, temporary buffer and view
  destruction only retire host/GPU resources.
- Presenter priority callbacks save screenshots to host files, not the guest.
- IRQ notification invokes external handlers after reservation release. Guest
  writes inside runtime/HLE/kernel handlers outside video_core remain part of
  the team's separate writer inventory; this delta does not certify them.

## Vulkan controls

Each process first performs a real T37 device fill / download and reaches the
real MemoryManager::TryWriteBacking, producing 4096 bytes of GPU pattern 0x22.
For ownership cases, the guest thread reserves the label/result span first.
Fixed CP writers must block; the guest executes its original 16-byte VMOVUPS and
releases, then the CP publishes last. Final 128-byte snapshots must exactly
match expected results, including untouched query padding and vector tails.
IRQ handlers acquire the same label span themselves and check data then label,
so a leaked reservation across IRQ would deadlock/fail the bounded test.

The negative build omits only the CP reservation; the guest still owns its span.
It waits until the real CP writer has stored, then executes the original guest
instruction. A final-byte mismatch must be detected with exit 42. This isolates
the ownership defect from GPU-completion ordering.

Five additional gate pairs retain real Vulkan work with a timeline semaphore:
EOP64, EOP IRQ-only, ASC RELEASE_MEM64, EOS32 and an occlusion dump. The positive cannot publish the label/query or IRQ until the gate opens. The completion-wait negative publishes a result or IRQ while the gate is
still zero and GPU marker bytes remain zero, and exits 42. The gate is released
and resources drained before destruction. GDS-to-memory separately verifies a
real 16-byte TryWriteBacking and observes its bytes inside the IRQ handler.

With readbacks configured Precise, a separate cached-label pair initializes
128 bytes from a real GPU buffer. A diagnostic post-store invalidation overwrites
the fresh EOP label before IRQ; the fixed pre-store preparation preserves it.
This isolates cache preparation from the reservation-negative controls and
records the actual 128-byte TryWriteBacking. The default readbacks mode is
Disabled, so this case explicitly enables the supported readback path.

Accepted checks: 22 positive writer cases; 12 ownership negatives; five positive
GPU gates, five premature-publication negatives and one late-invalidation negative. The original T37 ownership control
and all 14 existing content/readback checks pass. The three Switch consumers
compile and pass TLS/forbidden-ISA audit. Hardware ordering, composed ELF/NRO ABI
and console performance remain outside this bank.

Reproduce in WSL ext4 with CI clang-19/libc++ and retained T37 objects:

```
/usr/bin/python3 /home/icasula/e3-t46-cp-write-ownership/tests/t46_cp_ownership/build.py /home/icasula/e3-t46-NEW
/usr/bin/python3 /home/icasula/e3-t46-cp-write-ownership/tests/t46_cp_ownership/check_artifacts.py /home/icasula/e3-t46-NEW
/usr/bin/python3 /home/icasula/e3-t46-cp-write-ownership/tests/t46_cp_ownership/inventory.py /home/icasula/e3-t46-NEW /home/icasula/e3-t46-NEW/routes.json
```

`--resume` is limited to a controlled existing bank: it reuses matching compile
commands only when the prior source/object ordering, source bytes and complete
PC header fingerprint match. It does not relax checks. Test definitions
T46_CP_NEGATIVE, T46_SKIP_COMPLETION_WAIT and T46_LATE_INVALIDATION are used only in the named negative
PC binaries; Switch compilation uses neither definition nor observer hooks.
Results include commands, route/callback inventory, identities, byte snapshots,
negative logs, original 1686 dependency map and first-present PNG.
