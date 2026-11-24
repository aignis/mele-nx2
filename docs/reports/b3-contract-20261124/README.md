# B3 contract correction

Delta over [3b940ae0](https://github.com/aignis/mele-nx2/commit/3b940ae07c2c102e1f03ac9a3d591aff8bd51250) on
origin/e1/b2-b3-publication. B2 source and all three B2 object variants are byte-for-byte
identical to the accepted component. WRITE_DATA source is also byte-for-byte identical.
Proof and hashes: unchanged-proof.json. No multicore guest execution is enabled.

## 64-bit label at 4 mod 8

put_label keeps a single 64-bit release store when the address is 8-byte aligned.
A valid 8-byte label at address 4 mod 8 now writes HIGH first with relaxed ordering,
then LOW with release, and increments st_label_split exactly once. This applies to
data_sel 2 and clock/performance modes 3/4. It restores the legacy dword values without
issuing a faulting unaligned 64-bit STLR. st_bad in put_label is reserved for addresses
not aligned to 4 bytes; a failed range check returns without accessing guest memory.
Other malformed-packet accounting elsewhere in process is unchanged.

The split counter is included in the existing bounded-frequency submit diagnostics
(first four / every 256 submissions); no separate logging loop is added. Its existing
single-producer diagnostics contract is unchanged; it is not a new multicore counter.

The fallback is NOT an atomic 64-bit publication. Its LOW word may be polled with
acquire: observing new low publishes the preceding high store and prior data writes.
The high store alone is not a publication signal. No concurrent 64-bit load at the
4-mod-8 location is permitted or tested; no claim of nontearing 64-bit fallback exists.

## Shared ARMv8 access contract

runtime/bare/label_access.h defines label_store64_release and label_load32_acquire.
GNM uses the store helper for aligned labels; wait_ready in lift_pm4_queue.c uses the
load helper (address low bits still select byte swapping, not misaligned loads).
The normal 8-byte label is naturally aligned to 8 bytes in normal shareable memory;
a naturally aligned 32-bit poll must be wholly within its low OR high half. Polling
must never be wider than the publication. Observing the new half with acquire orders
following reads after the data writes preceding the release. Two separate polls do
not constitute a combined 64-bit snapshot. Storage lifetime remains stable throughout.

This is an explicitly ARMv8 guest-byte-arena overlapping-access contract using compiler
atomic builtins, not an assertion that differently typed ISO C _Atomic objects have a
portable mixed-size C11 synchronization guarantee. Host x86 and QEMU do not prove ARM
weak-memory correctness. Hardware litmus remains the final validation.

Both runtime/host/Makefile and runtime/switch/Makefile.runtime-lift compile the generated
GNM TU and lift_pm4_queue.c with -fno-strict-aliasing. Both objects explicitly depend on
the common header (and Makefile), forcing rebuild on contract or recipe changes. Flags
are scoped to these two objects, not globally applied to unrelated runtime TUs. Host
Makefile mixed line endings were preserved except the modified rules' line endings.

## Checks

`python3 tests/e1_b2_b3/run.py /home/icasula/e1-b3-NEW`:
- B2 native-host 2 writers / 4 readers same-bucket stress PASS.
- B3 2M nontearing aligned label writes with concurrent reader PASS.
- 200k acknowledged rounds EACH: MP64, MP32, WRITE_DATA middle flag, aligned 64->32 LOW,
  aligned 64->32 HIGH, and split LOW publication with high-word verification: PASS.
- For both mixed modes, writer publishes k | (~k << 32), consumer polls the selected
  half via the common acquire helper, then asserts the unrelated data is exactly k.
  Release/acquire acknowledgment prevents next-iteration overwrite of data. No wider
  concurrent label load is used in mixed/split modes.
- Split case checks both dwords, unchanged st_bad, exact st_label_split increments,
  clock modes 3/4, malformed alignment and out-of-range no-access behavior: PASS.
- Same B3 suite under clang ASan+UBSan: PASS.
- Existing PM4 scheduler test (ready/suspended ordering, nested IB, byte swap modes,
  timeouts) against the modified real lift_pm4_queue.c: PASS.
- DevkitA64 O2 GNM + PM4 and unchanged B2 variants compile; 7-object ISA audit has zero
  MRS TPIDR_EL0 and zero forbidden instructions. New helpers lower to STLR X / LDAR W;
  split path lowers to STR W (high) then STLR W (low).

`python3 tests/e1_b2_b3/run_arm.py /home/icasula/e1-b3-arm-NEW` executes the unchanged
production B2 macros under ARM64 user-QEMU: 2 writers, 2 readers, 400k writer attempts,
219403 accepted hits, zero broken pairs. It does not validate weak ordering on hardware.
The complete extended B3 suite was also cross-compiled with aarch64-linux-gnu-gcc O2,
-fno-strict-aliasing and run under user-QEMU: PASS (labels-arm-run.log).

The REAL host and Switch Makefiles were additionally invoked for just sw_gnm_driver.o
and lift_pm4_queue.o in isolated artifact directories, not their default/NRO targets.
Both generated-source recipes compile successfully with their actual -fno-strict-aliasing
flags. Extra-commands.json and make-*-leaves.log contain exact commands and compiler
output. Environment: DEVKITPRO=/opt/devkitpro, DEVKITA64=/opt/devkitpro/devkitA64.
Actual Switch recipe objects pass a separate ISA audit (recipe-isa.json), again zero
MRS TPIDR_EL0 and forbidden instructions. This checks both the standalone test commands
and the real generated-GNM/platform-consumer recipe, without constructing any NRO.

Complete local evidence: /home/icasula/e1-b3-contract-evidence-20261124 and
/home/icasula/e1-b3-contract-arm-20261124. Commands, results, provenance and key
disassemblies are versioned here. B2 and WRITE_DATA preservation are explicitly tested.
Implementation/component checks complete; independent acceptance of this B3 correction,
integration/build, deployment and console validation remain pending.

## Extended Switch 2 litmus proposal (not run)

Retain the previous B2 hardware plan unchanged. For B3, pin writer/reader to distinct
permitted cores, record build/run identity, actual masks and priorities, and compile
both TUs with O2 / -fno-strict-aliasing / soft TLS; audit the final executable.

Run separate acknowledged MP tests for aligned 64-bit release values
k | (~k << 32) observed through LOW acquire and HIGH acquire 32-bit polls. Each test
must validate >=1e9 rounds, with new flag implying unrelated data equals k; require
zero stale-data failures and progress from both threads. Use a release/acquire ack in
the reverse direction so subsequent writes cannot invalidate the data assertion.
Do not join two independent half reads and claim that pair was atomic.

At address 4 mod 8, poll LOW with acquire, then check HIGH equals ~k and the published
data equals k. Require exact split-counter delta after joins and no st_bad increments.
Add direct cases for data_sel 2/3/4 checking both dwords and the counter. HIGH alone is
NOT a supported publication flag for split labels, and 64-bit polling of the fallback
is explicitly excluded. Test unsupported misalignment separately, with no guest access.
A main-thread watchdog must verify progress; collect worker-local results without loop
I/O, persist final counters after joins and preserve failure seed/build/run identity.
One-core fallback runs are scheduling checks, not the ARM weak-order multicore litmus.
