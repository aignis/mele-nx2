# Spin-yield minimal preservation fast path ? 2026-11-23

The fast path preserves state and passes the full game gate. One paired,
instrumented ext4 A/B reduces time to IME by 18.101101s (3.411%,
1.0353x). This is a modest gain; it does not explain the whole
historical 218s to541s change or establish60fps on console.

| Case | IME seconds | Flips | Spin fast hits | Exhausted slow calls |
| --- | ---: | ---: | ---: | ---: |
| Fresh control4aee65cf + counters | 530.701801 | 3225 | 12396876 | 3136 |
| Fast path3fb2647 + counters | 512.600700 | 3198 | 11778984 | 2936 |
| Historical4aee65cf reference | 540.950604 | 3222 | unmeasured | unmeasured |

The new run is 5.241% below the historical reference; the paired
comparison above is the useful comparison. Fast hits represent 99.97508%
of measured spin entries. Slow calls are not necessarily yields: the existing
C guards can suppress them. Both runs reach `IME_NAME opened` with zero
UNMAPPED/BAD_FREE/STACK_CHK, max flat block/flip interval0s, and no competing
QEMU detected. The monitor ends by SIGINT (rc124) after IME.

Both runs use quota4096, ME1_FAST_HLE=1, CROSS every5s, the same466 corpus
objects and byte-identical guest image. Both were built before either timed
run; the control ran first. The control's only source overlay adds the same
fast/slow diagnostic classification to its C helper; its old704B assembly
stub stays intact. See `ab/control-counters.patch`. Production has no diagnostic
counter stores. The instrumented fast stub adds four integer counter instructions.
This is a single pair with live host workload, not a counterbalanced performance
study. Flips differ and are reported independently, not converted to console FPS.

## State and quota contract

The production assembly fast path is14 instructions and32B of aligned stack,
saving only x16/x17/NZCV. It accesses no SIMD, FPCR or FPSR and calls no C.
It consumes only `left>1`, exactly once, from the same32-bit scheduler counter
used by C dispatch ticks. Left0/1 stays unchanged for C, which resets once and
retains the disabled/start/HLE/runnable guards. The slow path restores entry
scratch state before the unchanged704B preservation frame and C helper.

`lift_quota_left` is a4-byte GLOBAL HIDDEN OBJECT in the Switch object, not TLS.
This deliberately retains the original scheduler-global cooperative contract;
it does not assume that a future native-thread scheduler can share it safely.
A native-thread migration must change both C and assembly accesses together.
Rebuild lift_threads.c and lift_spin_yield.S together because the symbol changed
from a C-local name to the hidden shared name.

The800B initialized register fixture compares every byte of x0-x30, q0-q31,
NZCV, FPCR, FPSR and SP on the fast branch and slow branch with an actual
cooperative worker yield. GPR seeds have distinct nonzero16-bit pieces; vectors
have different bytes per lane. The helper deliberately clobbers all caller
GPRs and all32 vector registers (including upper halves). Both4096 and1000 pass.
The fixture embeds the production `lift_quota_tick` body and checks C/assembly
quota sharing plus disabled/start/HLE/no-runnable guards. Fast NZCV/GPR and slow
SIMD/FPCR/FPSR negatives all fail as required. Detector controls also pass.

Both actual linked ELF prefixes are checked: control starts with the old704B
allocation; variant starts with the new32B minimal save. The466 object hashes
match between banks. Production Switch stub and lift_threads.c compile with
devkitA64, and both executable sections contain0 AXFLAG/XAFLAG/CNTVCT_EL0/
GCSPR_EL0/TPIDR2_EL0. No NRO was linked. Object results/disassembly are under
`~/e1-spin-fastpath/switch-object/`.

## Reproduce

All work is under `~/e1-spin-fastpath/` on ext4; no /tmp workspace.
From its `src` checkout run `python3 tests/spin_yield/run_contract.py NEW_OUTPUT`
and `python3 scripts/bench_spin_fastpath.py --dir NEW_EXT4_DIR`. The latter
prepares the parent control, both builds, input checks, fresh process checks,
serial gates and verified JSON. Source inputs default to the sealed local game
bank and are copied into ext4. Raw measurements are in
`~/e1-spin-fastpath/ab/`; final unit outputs are in `contract-final/`.
The wait excluded E2's timed runs; before launch the driver checks
`ps -C qemu-aarch64` and the actual static-QEMU comm, then monitors competing
QEMU every second. No integration/me1 changes or NRO builds were performed.
Horizon, complete guest/HLE coverage and initial FP policy remain pending;
this does not establish full MXCSR equivalence.
