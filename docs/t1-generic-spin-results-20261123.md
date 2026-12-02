# Generic ABI2 cooperative read-loop policy ? 2026-11-23

The generic rewrite and both full-game QEMU gates pass. Review is pending;
this branch is not integrated and no NRO was built.

| Quota ELF/effective | CROSS schedule | Result | Seconds | Flip |
| --- | --- | --- | --- | --- |
| 4096/4096 | 1 s pulse every 5 s | IME_NAME opened | 624.071 | 3251 |
| 1000/1000 | 1 s pulse every 5 s | IME_NAME opened | 823.194 | 5988 |

Both runs use source revision 02874a89f084e0fd3ff75ac3e811976102e0c234,
pass the 468-object ABI2 guard, and have no STALL/fault. The monitor stops on
explicit internal IME open with SIGINT (rc124), not resource-load milestones.
The input schedule starts 5 s after first pad read; pulses can be missed when
the game does not poll. Raw logs and result.json are in
`out/t1-generic-spin-q{4096,1000}-20261123/`.

The call-free read SCC rule covers 4277 sites in 174 chunks; 292 of the 466
corpus objects stay unchanged. Two full rewrites produced identical output
hashes. Six sites are in code_135. Its SCC with target read 0x6a29b8 is ticked
at backward target 0x6a29a0. These addresses occur only in coverage evidence,
not the detector. Calls on the optional exit path do not hide that direct cycle.
The rule cuts guest arithmetic, writes, calls and indirect transfers. It admits
only scalar polling guest instructions, with explicit ABI2 exceptions for the
read-only context getter and PF/OF byte stores. It can also admit read-only
pointer traversal: syntactic detection does not prove shared/volatile ownership.

The existing register-preserving stub now calls the existing guarded quota
policy. The fixture tests x0-x30, all q0-q31, NZCV, FPCR/FPSR and SP balance;
a cooperative worker releases the rewritten spin at exactly 4096/1000 ticks.
Both positives pass; omitted SIMD/FPCR/FPSR restores each fail. This fixture
uses swapcontext; the game gates exercise the actual fiber runtime.

The staging compiler hash matches the sealed corpus toolchain. The launcher
checks all rewritten object hashes before linking. An independent ELF body
comparison verifies the linked rewritten function, assembly stub and C helper
against the new objects, masking relocation words and checking resolvable
CALL26/JUMP26 targets. Both ELFs pass. See `linked-policy-proof.json` in each run.

Reproduce the pass and tests with the commands in
[tests/spin_yield/README.md](../tests/spin_yield/README.md). Assemble using
`scripts/prepare_generic_spin_policy.py`, then run the T1 launcher with
`--unit abi2 --spin-policy-dir POLICY --quota 4096` (or 1000),
`--cross-period 5 --seconds 900 --revision REV --out NEW_RUN` in WSL.
Check pgrep for qemu-aarch64-static before claiming the bank.
Verify link with `scripts/verify_spin_policy_link.py RUN POLICY`.

Counts by chunk, provenance hashes, gate results and limits are in the adjacent
JSON. Historical M1/F22, original corpus and integration/me1 remain intact.
Horizon, complete guest/HLE crossing coverage and initial FP policy remain
pending. This bank does not establish complete MXCSR equivalence or preemption.
Times are diagnostic, not a controlled performance comparison (ELF verification
overlapped quota1000). Independent Investigator review precedes integration.
