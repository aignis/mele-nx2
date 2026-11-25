# T38: existing console litmus vs ad4b4a71

Task branch e1/t38-litmus-delta, based on ad4b4a71. No game runtime, corpus,
renderer, integration branch, dist artifact or console file is changed.
This corrects the provenance gap in the T22 handoff: Switch evidence already
exists for specific B1/B2/B3 primitives. It remains a short smoke, not 1e9 closure.

## What actually ran

Source a9ab8b53, accepted contracts #594 and deployment/download #595-596;
record b2668157 / #597. The sealed project sources match the committed source.
NRO: 379,077 bytes; SHA-256
941d5ddf0a90cd107515ba3ab2ca14e0511a4b3a8bd3d3f87f2ef9b6f7ddcc63.
ELF SHA-256 e5016a9625bbb6169bb1bfbcd901a406e5864a7d85636376fab422ed5069cfcb.
Both contain build ID mc-133d1bfcadde5840, matching RUN_BEGIN/RUN_END in the
7,081-byte hardware log, SHA-256
d1b087d5d734fba19dfeda1285902733e405150835d7bcb7fd78a5bc4ccdb9b0.
The original download manifest is preserved in download-manifest.json.gz, with a
normalized JSON copy beside it; both are verified, including size.
The console log reports build ID, not an executable SHA: association with that
NRO also uses the sealed deployment record, not a claim of runtime hash attestation.
A same-sized modified NRO retaining the build ID is rejected by the new comparator.

The comparator verifies every disassembled instruction word of B1 helpers,
b2_publish/b2_read and the inlined worker in the actual NRO against its ELF.
comparison.json includes PCs, opcodes, instruction hashes, raw worker counters,
actual durations and component comparisons. Full disassembly is in evidence.tar.gz.

## Coverage reusable by this candidate

| Existing hardware case | ARM actually exercised | Observation and candidate coverage |
| --- | --- | --- |
| B1 weak, 3 s | STR data then STR flag; LDR flag then LDR data | 25,262,947 MP witnesses / 52,279,349 reader samples. Positive sensitivity of the weak control; no need to repeat it. |
| B1 release/acquire, 3 s | STLR flag; LDAPR flag then LDR data | 29,166,335 samples, zero MP. The assembly is byte-identical to ad4b4a71 tests/b1_mp_switch/b1_mp.S. |
| B1 fenced, 3 s | DMB ISH before each STR X; DMB ISHLD after each LDR X | 7,931,903 samples, zero MP. Same generic GPR barrier primitive in the candidate, without covering its new indexed/vector/byte lowerings. |
| B2, 2 s | LDAXR/STXR writer claim, DMB ISH, pair stores, STLR sequence; LDAR sequence + pair loads + ISHLD + revalidation | 10,376,462 hits + 25,697,008 misses, zero bad pairs. The whole writer macro and reader validation are identical to ad4b4a71. The OLD quota was GLOBAL ADRP/ADD at ELF 0x204c/0x2050, so this does not cover the candidate's TLS quota. |
| B3 aligned halves, 1.5 s | STLR X label, acquire 32-bit half readers (LDAPR W in installed A78c build), reverse acknowledgments | 350,884 publications, zero bad/MP. Candidate label_access.h is byte-identical. Does not exercise concurrent whole-64-bit streaming reads or actual 32-bit/WRITE_DATA producer routes. |
| B3 split, 1.5 s | STR W high then STLR W low; high reader also acquires low commit | 350,212 publications, zero bad/MP. Covers the candidate split low-commit helper protocol, not independent high-half publication. |
| Horizon, 1 s | Same-core 0x2c tight loops with CNTPCT | One worker progresses, the other zero. NONE_OBSERVED; no universal scheduler conclusion. This profile is not rerun for T38. |

Hardware process mask was 0x3f. B1/B2/B3 used cores 0/1, singleton masks 1/2,
priority 59 and zero initial/final SVC errors; controller priority was 44 on core 1.
These are recorded grants for that probe/run, not assumed rights of a future NRO.
All seven phases completed with no persistence error. No corrected phase reaches
1e9; B1 corrected cases do not even reach the old probe's own 1e8 sample goal.
The old success status must not be promoted to full multicore game validation.
The candidate's static RBP/CFG/offset/context proof stays in T22; a primitive smoke
neither supplies nor invalidates that separate final-corpus audit.

## Pending-only delta for one short composition

The existing probe UI, CoreMask selection, spawning, cancellation, joins and append/
fsync/error handling are reused. Default Makefile selects MC_T38_PENDING. Six phases
of 2 s each, plus startup/persistence/two-second summary; no old weak/GPR/Horizon or
half-label phase is scheduled again. Every positive status is SMOKE_SAMPLES.

1. B1 indexed Q store/load: exact final lowerings code_018 0x110912 and code_022
   0x14a041, including DMB ISH / STR Q0 and LDR Q2 / DMB ISHLD. Two-lane monotonic
   streaming distinguishes legal mixed vector snapshots from an older data lane.
2. B1 indexed byte: exact code_012 0xb92d5, RSP+RBP-0x20, with DMB ISH / STRB W20.
   Payload/flag MP uses reverse acknowledgment to permit byte wrap without ABA.
3. B2 candidate macros with TPIDRRO_EL0, TLS+504 and TPREL quota. One reader's
   exhausted quota must miss and stay 1; the other must still hit while both writers
   alternate colliding keys. A setup-only sequence-saturation check uses the same macro.
4. B3 actual put_label data_sel=1, 32-bit release label and acquiring payload reader.
5. B3 actual process_locked WRITE_DATA with a MIDDLE-dword flag and distinct final
   sentinel, checking payload and preceding packet data after acquire. One writer
   owns probe counters; this does not replace or validate the GNM service lock.
6. B3 full 64-bit synthetic streaming label plus data_sel=3/4 CNTPCT labels. Whole
   acquire reads check synthetic low/high consistency and per-clock monotonicity.

Producer slices are compared exactly with ad4b4a71 source; B1 snippets are tied to
its frozen final-source hashes. The installed A78c compiler emits LDAPR for the C
acquire helpers, not LDAR; the final disassembly is checked accordingly. B2's manual
sequence validation still uses LDAR. Neither the probe nor QEMU exercises GPU/DMA
or closes E3's separate guest-write/readback ownership work.

## Checks and handoff

Host logic, ASan/UBSan, injected MP and wrong cache-target controls, affinity/start
failure cleanup, real append/fsync/short-write/EINTR/IO errors: PASS. QEMU executes
all six pending cases with actual B1/B2 assembly: PASS; not weak ARM/Horizon proof.
Final linked ELF/NRO compatibility, all selected NRO instruction words vs ELF,
soft TLS and forbidden-ISA audit: PASS (zero MRS TPIDR_EL0, zero forbidden ops).
The provenance checks run before compilation; results/logs are archived here.
The published artifact only normalizes outer producer separator whitespace and
verification metadata after those runs: it is rebuilt and its COMPLETE .text is
byte-identical to the executed ELF; final NRO/ELF/ISA checks pass separately.

Build only the pending profile with:

```
python3 -B probe/multicore_litmus/verify_pending.py /home/icasula/t38-NEW
```

Forensics reproduction:

```
python3 -B scripts/t38_compare_console_probe.py /home/icasula/e1-multicore-litmus-20261124/project /home/icasula/e1-t38-console-input /home/icasula/t38-compare-NEW
```

E2's prepared artifact and hashes are in pending-artifact.json; exact build path:
/home/icasula/e1-t38-evidence/delivery-published/project/multicore-litmus.nro.
Do not substitute an earlier gates/project output: equal file size is insufficient.
The E2 composition can use this pending-only profile in one short probe. On console,
require the new build ID, expected=6, ran=6, every required reader's samples/hits,
zero bad/mp_bad/errors/incomplete/cancelled/io_error and actual per-worker masks.
Archive the matching RUN_BEGIN...RUN_END span from the append-only log.
No new console run, transfer or deployment is claimed. Long-count criteria and
real-game/runtime/GPU acceptance remain separate from this requested short test.
