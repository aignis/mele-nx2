> B3 alignment/mixed-width contract superseded by [contract correction](../b3-contract-20261124/README.md). B2 remains unchanged and accepted at component level.

# B2 / B3 publication, fixed cooperative official 08 base

Base b7c80611, branch e1/b2-b3-publication. This is an isolated delta, not a multicore
promotion. Implemented and component checks PASS; independent review pending. Not
integrated, not built into NRO, not deployed, not validated in console. PROGRESS updated.

## TLS decision before choosing B2

Installed devkitA64 supports -mtp=soft. A compiled 64-KiB __thread probe calls
__aarch64_read_tp; installed libounce readtp.o implements MRS TPIDRRO_EL0 then loads
its pointer at +0x1f8. Neither the probe nor this helper contains MRS TPIDR_EL0.
Both installed archive disassembly and the probe are retained in the evidence. libnx.a
in libounce is a linker script selecting libounce.a, not the separate old libnx archive.

Horizon raw TLR and the C/ELF TLS allocation are different budgets. The raw region ends
at 0x200; libnx reserves ThreadVars (0x20) at its end and user slots from 0x180, leaving
12 pointer slots (96 bytes), matching the installed threadTlsAlloc comparison against 11.
A 64-KiB cache cannot be placed directly in those slots. ELF TLS is instead sized from
__tls_end-__tls_start and allocated/copied with each OS thread; explicit stack backing
must include its overhead. The installed threadCreate disassembly confirms those steps.
There is no demonstrated 512-byte limit on C TLS: do not confuse the raw TLR with it.

Primary reference implementations, corroborating installed artifacts:
[readtp.s](https://raw.githubusercontent.com/switchbrew/libnx/master/nx/source/runtime/readtp.s),
[thread.c](https://raw.githubusercontent.com/switchbrew/libnx/master/nx/source/kernel/thread.c),
[internal.h](https://raw.githubusercontent.com/switchbrew/libnx/master/nx/source/internal.h).
These upstream sources are explanatory references, not claims of a measured console
TLS allocation limit. Exact installed archive SHA is in hashes.json.

TLS is feasible using software TLS, but a static cache costs an additional 64 KiB for
every OS thread, including non-guest threads; 48 copies alone cost 3 MiB. Handwritten
TLS access would also need to preserve all guest registers around the helper or implement
a validated relocation sequence. Choose a fixed shared versioned cache instead: no new
TLS bytes, slots, allocator, teardown or TPIDR register dependency. Table grows from
64 KiB to 128 KiB: 4096 naturally aligned 32-byte entries {key,target,sequence,padding}.
Only dispatch_guest.S references this private table in executable code.

## B2 protocol and correctness

The suggested key=0 / destination / key protocol is insufficient for multiple writers.
One writer can publish its key after another has replaced its destination, and even
serialized writers can take the key A -> B -> A while a reader spans the updates.
Therefore use a genuine sequence number with writer exclusion, not a key-only check.

Writers use LDAXR/STXR to claim an even sequence as odd, once. Contention/exclusive
failure skips only the optional fill, never guest lookup or execution; no spinning,
blocking HLE, allocation or calls occur inside the claim. DMB ISH after claiming makes
the odd version visible before either STR payload write. STLR of the next even sequence
publishes both fields. Odd/saturated exits CLREX. Saturation at UINT64_MAX-1 freezes
the coherent entry rather than wrapping, eliminating version ABA even in principle.

Readers LDAR the version and reject odd; load key/target individually; DMB ISHLD before
reloading the version; reject if it differs. Only a stable even version, matching key
and nonzero target can branch. No 16-byte atomicity assumption remains. A concurrent
write causes a normal miss and full lookup. Readers do not wait for a paused writer.
Register saves, live flags, guest stack and slow dispatch contract are preserved. The
writer uses only already caller-clobbered registers within the existing SAVE frame.
Cache OFF .text is bit-identical to base (off-equivalence.json). This does not address
other multicore prerequisites B1/B4 or the cooperative quota global.

## B3 protocol

put_label data_sel=1 uses 32-bit release; 2 combines hi/lo into one 64-bit release;
3/4 publish one 64-bit clock value with release. New clock read uses CNTPCT, consistent
with the existing Switch CNTVCT-to-CNTPCT policy. Range and natural alignment are checked
before any release store, rejecting malformed locations with st_bad rather than issuing
an unaligned STLR. Valid aligned label behavior retains the same widths and values.

WRITE_DATA uses release on EVERY dword. There is no packet field identifying which
word is a CPU/WAIT_REG_MEM publication flag; it may be the middle word. Release only
on the last word would not publish preceding writes to a reader polling that middle
word with acquire. Consumers must perform matching acquire/LDAPR reads. Observing a
word publishes earlier writes, not later words or a whole packet atomically. WRITE_DATA
requires 4-byte alignment. ZPASS query writes and global PM4 service serialization are
outside this narrow requested delta; no claim that every other producer is now atomic.

## Checks and reproduction

`python3 tests/e1_b2_b3/run.py /home/icasula/e1-b2-b3-NEW` (new output directory).
B2 native-host C++ model uses atomic relaxed payloads to avoid C++ data races and the
matching fences around versions. Two writers alternate distinct colliding keys; four
readers assert matching target for every accepted hit. Four million writer attempts,
30,337,724 read attempts, 10,461,572 accepted hits, zero broken pairs in this run.
Saturation is also exercised. Host results do not prove ARM weak memory behavior.

B3 tests extract put_label and process VERBATIM from the production source into a small
host TU; only the clock is injected. There are no copied implementations of those
functions. One writer/reader execute 2M lo!=hi label writes while checking nontearing reads, and 200k rounds
each of MP64, MP32, and WRITE_DATA with a MIDDLE publication flag. Ack handshakes prevent
next-iteration data overwrites from invalidating MP assertions. Clock modes 3/4 and
unaligned label rejection also pass. Host counters have one writer, avoiding unrelated
PM4 statistics races. This is protocol validation, not whole-driver multicore approval.

`python3 tests/e1_b2_b3/run_arm.py /home/icasula/e1-b2-b3-arm-NEW` additionally extracts
production CACHE_FAST/CACHE_STORE macros without rewriting them, builds Linux ARM64
wrappers and executes under user-mode QEMU if the QEMU resource is free. Two writers,
two readers, 400k writer attempts, 171,493 accepted hits, zero broken pairs. It exercises
actual macro instructions and target branches; full SAVE/RESTORE dispatch is outside
that harness. QEMU over x86 does not validate weak ARM hardware ordering.

DevkitA64 O2 compiles production dispatch CACHE ON/OFF/STATS and the complete Switch
GNM TU. The latter applies the existing host_libc_patch.sed CNTVCT substitution to the
remaining old clock read before compiling (no source file beyond the allowed driver is
changed). TLS probe/helper audited too: 6 objects, zero MRS TPIDR_EL0, zero forbidden
instructions with the existing ISA audit. Disassemblies retain LDAR/STLR, LDAXR/STXR,
DMB ISH/ISHLD and the GNM release stores. No outline atomic library dependency added.

Local complete evidence: /home/icasula/e1-b2-b3-evidence-20261124 and
/home/icasula/e1-b2-b3-arm-20261124. Commands, hashes and concise logs are versioned here.
No NRO produced; forbidden files, Windows root, other agent trees and paused native
branch untouched. B5/2C-0 is on its separate branch and is not included here.

## Proposed Switch 2 hardware litmus (not executed)

Use a standalone test candidate, independently built by integration, with the generated
CACHE macros/wrappers and production B3 functions. Compile all touched TUs at O2 with
soft TLS and repeat the final binary ISA audit. Keep the guest game disabled: these
litmus do not need or authorize 2C-1/B1/B4 changes.

B2: pin two writers to different permitted cores, readers across the remaining allowed
cores (or share cores when only two available). Both writers alternate two keys in the
SAME bucket and corresponding distinct target sentinels, with the real bounded fill.
Run until >=1e9 reader attempts, recording misses, fills, accepted hits and mismatches;
require nonzero progress/hits from every reader and zero mismatched key/target pairs.
Report each actual core mask/priority before starting, no worker-loop I/O. Include key
A/B/A reuse and a separate sequence saturation case. A cached pointer remains immutable
code throughout the test; do not test lifetime by freeing code concurrently.

B3: writer and reader on distinct permitted cores; 64-bit labels alternate lo!=hi and
reader uses matching aligned acquire loads. Then run acknowledged MP data->label tests
for both widths and WRITE_DATA middle flag, >=1e9 validated iterations each, accepting
no torn label or new flag with old data. Ack is release/acquire in the reverse direction.
Exercise 3/4 with actual CNTPCT for monotonic whole 64-bit observations; do not assume
high and low halves differ in every timestamp. Maintain per-thread local counters and
a main-thread progress watchdog; log final counters only after joins and persist logs.
Pass requires zero errors and healthy progress, not an absence of observations. Fail
must retain run/build ID, masks, counts and seed. One-core fallback is a scheduler check,
not the weak-order litmus; do not label it a multicore hardware pass.
