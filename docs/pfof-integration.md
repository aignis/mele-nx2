# Persistent PF/OF integration for independent review

Implementation: `06e57b3`, branch `e1/job-memory`, worktree
`V:/masseffect/me1-sw2/out/wt-job-memory`, based on `684ce3e`.
Results and SHA-256 inventory: [pfof-integration-results.json](pfof-integration-results.json).
All paths below refer to `V:/masseffect/me1-sw2/out/pfof-integration` unless stated.

## Representation and reuse

The adapted GuestContext prefix retains the installed PS4Recomp C backend fields
through MMX. PF, AF and DF reside at 0x9c/0x9d/0x9e in host memory; ARM NZCV has
N=SF, Z=ZF, C=!CF and V=OF at canonical boundaries. `arm_nzcv` is at 0x330;
the host context is 832 bytes. The separate scheduler ThreadCtx remains 640 bytes.
The requested semantic reference is historical PS4Recomp 90b3df8. Its object is
absent from the shallow installed clone: the frozen local `recomp_context.h`
prefix matches field for field through MMX, but exact historical provenance
requires independent verification. This is not a reconstruction of that backend.
The prepared lifter starts from installed revision 4516e7a6 with existing local
changes and the earlier CPU fixes; its full before/after manifest is preserved.

Main and each fiber own context storage; reused slots reset it. Hosted builds
use a per-OS-thread active pointer and default main context; freestanding boot
uses its existing single-CPU model. Accessor v1 returns the pointer in x16 and
preserves other registers, vectors, NZCV, FPCR/FPSR. It does not yield or consult
guest memory. FS:[0x70] remains a numeric guest TLS value, x27 remains guest FS,
and x18 is reserved. The accessor saves 688 bytes, plus adapter/getter stack;
its hardware cost is unmeasured.

Integer/FP producers update independent PF and canonical OF. Consumers, flag
stack operations, LAHF/SAHF and block boundaries use that representation.
Dispatcher/HLE bridges materialize historical CF/ZF/SF/OF fields and restore
caller flags across host calls and nested callbacks. This materializes flags,
not a full snapshot of every historical GuestContext register field.
`prepare_lifter_cpu.py --pfof` is opt-in; no full game corpus was regenerated.

## CPU gates

- `producers-final`: 181 encodings, 16 trials each, 2,896 defined-flag checks,
  zero differences between native Windows x86 bytes and emitted AArch64 in QEMU.
  Covers directed arithmetic, logical, ADC/SBB, shifts/rotates including zero,
  memory/LOCK forms, XADD/CMPXCHG, strings, POPCNT, PTEST and flag transfers.
  Undefined AF/OF/CF cases are masked as recorded per case/trial. Sequential
  LOCK forms do not prove atomicity or concurrent correctness. This is directed,
  finite input coverage, not exhaustive instruction correctness.
- `gates-review-final`: 640 selected SETcc decisions, PUSHFQ under mask 0x8d5,
  and 768 Jcc/CMOVcc decisions all match. Selected blocks are regenerated;
  unrelated historical templates remain. Native records are regenerated too.
- `negatives-set`: original 44 condition differences and two PUSH word
  differences remain reproducible; mutation/fault/truncation/index/case controls
  retain their expected exits. `negatives-cc`: original 56/768 differences and
  hardened ID/scenario/record controls retain expected exits. Synthetic matching
  controls test comparator acceptance, not CPU execution.
- `runtime-review-final`: actual runtime accessor, context, Switch scheduler,
  dispatch and HLE bridge execute on AArch64/Linux/QEMU. Positive errors=0;
  wrong-accessor exits 3, shared-context exits 1, old-HLE exits 1. The old-HLE
  control reports 90 failed checks. Guest bodies and HLE service are fixtures.
  Main, two fibers, slot reuse, 12 callbacks, 24 dispatches, 24 HLE entries and
  12 external dispatches are checked. A separate OS-thread case is PC-only.

## Switch ABI through hosrun, not Horizon

`switch-review-final/switch-abi` contains the ELF, patched ELF, NRO, map,
symbol list, static check, report and the nine copied production objects used
in the link. Make was forced with `-B`; no historical CPU candidate was rebuilt.
The NRO passes static validation and hosrun under QEMU, errors=0 with the same
fiber/HLE counts above. The NRO hash before/after execution is identical.
No console execution or Horizon claim is made. The test is ME1-PFOF-ABI,
not a full game image. No FTP was performed.

`fp-final` remains the FPCR/FPSR regression: two positives pass 36/36, three
negatives each fail 35/36. The newly rebuilt scheduler object has the same
SHA-256 as its input; 61 ctx_switch instructions match the historical full ELF.
`runtime-contracts` retains shim-return/span positive and negative regressions.
The repaired host Makefile thread assembly rule also compiled successfully in
`host-rule-review`. The prepared lifter's Go tests and vet pass in the preserved
`go-test-v3.txt` and `go-vet-v3.txt` logs.

## Reproduction and provenance

From the worktree (use fresh output directory names):

```powershell
python -X utf8 scripts/check_flag_producers.py --lifter ../pfof-integration/lifter-v3 --out ../pfof-integration/NEW-producers
python -X utf8 scripts/check_pfof_blocks.py --lifter ../pfof-integration/lifter-v3 --fixtures ../e2-pfof-contract --out ../pfof-integration/NEW-gates
wsl -e python3 /mnt/v/masseffect/me1-sw2/out/wt-job-memory/scripts/check_guest_context.py --out /mnt/v/masseffect/me1-sw2/out/pfof-integration/NEW-runtime
wsl -e bash /mnt/v/masseffect/me1-sw2/out/wt-job-memory/scripts/check_guest_context_hosrun.sh /mnt/v/masseffect/me1-sw2/out/pfof-integration/NEW-switch /tmp/me1-hos-build/src/hosrun
```

The producer runner captures input hashes before building and verifies them after
execution. Its manifest binds prepared Go sources, exact emitted/rewritten
assembly, native/AArch64 binaries and raw records. Runtime result hashes match
the final source bytes. `review-evidence/sources` freezes the 27 implementation
files; `installed-recomp_context.h`, lifter manifest and patch are also retained.
The versioned results list 222 evidence files with size/SHA-256, implementation
Git blobs, raw and LF-normalized source hashes, compiler/QEMU versions and hosrun
hash. Binary hashes refer to actual retained builds; test stubs and adapters are
explicitly present alongside their commands/logs.

The historical CPU/M1/FP candidate's three files were rehashed against its
original manifest and are unchanged. Its manifest now explicitly lists PF/OF
as pending: this fix has not been applied to that candidate's corpus or NRO.
Do not infer corrected production behavior from these CPU/ABI fixtures.

Pending: independent review, Horizon, whole-corpus relift/relink, full producer
and operand coverage, concurrent atomics, x87/MMX integration coverage, longjmp
and complete HLE services, MXCSR equivalence, hardware stack/performance costs.
No additional work block is opened by this handoff.
