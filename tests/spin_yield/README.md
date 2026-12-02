# Generic ABI2 cooperative read-loop policy

`tools/rewrite_spin_yield.py SOURCE OUTPUT` writes only changed chunks and a
stable manifest. `scripts/prepare_generic_spin_policy.py OUTPUT` assembles them
with the hash-checked compiler of the sealed ABI2 corpus. Originals stay intact.
The QEMU launcher accepts `--unit abi2 --spin-policy-dir OUTPUT --cross-period 5`.
All rewritten object hashes are checked before link and included in result.json.

The pass builds the direct instruction CFG, cuts calls, indirect transfers,
guest memory writes and non-polling guest instructions, then finds cyclic SCCs.
It inserts a tick at every backward-edge target within a read-containing SCC.
This guarantees each admitted direct cycle encounters a tick. Register-only
compute loops, arithmetic scans, copies and call-containing cycles are excluded.
Alternative paths containing calls do not hide a call-free cycle.

ABI2 bookkeeping exceptions are the read-only `_recomp_guest_context_v2`
getter and `strb w4/w5,[x6,#0x9c/0x9d]` PF/OF stores. Stack stores are allowed.
These are explicit ABI2 contracts, not guest addresses. The pass is conservative:
syntactic reads do not establish volatile/shared ownership, and excluded cycles
may still wait. It does not handle indirect cycles or provide preemption.

Injected calls preserve LR around the existing assembly stub. The stub saves
x0-x18, full q0-q31, NZCV, FPCR/FPSR; x19-x29 follow the C callee-save contract.
`lift_spin_yield_c` now uses the existing `lift_quota_tick`, including its HLE
and runnable-fiber guards, rather than yielding on every loop iteration.

Run `python tests/spin_yield/test_detection.py` for detector controls and,
in WSL, `python3 tests/spin_yield/run_contract.py NEW_OUTPUT` for AArch64/QEMU.
The latter tests all GPR/SIMD/system-state preservation and a cooperative worker
that releases a rewritten spin after exactly 4096/1000 ticks. Its C callback is
a small quota/swapcontext fixture; the full game runs exercise the real runtime.
Negative binaries omit SIMD, FPCR or FPSR restoration and must fail.

The historical address-specific instrumenter and F22 artifacts are retained as
comparison evidence. No console/NRO pipeline is built by these commands.
Horizon, full guest/HLE crossing coverage and initial FP policy remain pending;
this is not complete MXCSR equivalence or a multicore scheduler claim.
