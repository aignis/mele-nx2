# Step3b native guest threads: blocked game gate

Source revision a1f22d9 from accepted Step3a52df22bb. Default remains cooperative;
ME1_NATIVE_THREADS=1 explicitly enables real guest OS workers. This branch is
for independent review and is not accepted for integration.

The hardware prerequisite is closed: decision479 records40/40 unaligned LSE2
cases on Switch2. Decision477 supplies the Horizon policy implemented here:
dynamic CoreMask,priority0x2C,round-robin preferred core/full allowed mask,
migration yield then50-100us sleeps,and short ISB hints. PS4 affinity/priority
are metadata only. Host pthreads inherit taskset;each owns4MiB OS stack,the
existing1MiB guest stack,FS block and LiftGuestContext. OS join/exit completes
before slot recycling;detached workers are reaped during later creates.

Root TLS activation now runs on the actual guest-entry OS thread. Name-cache
state is per-thread;IO4 owns shared pad/audio/IME state with render released
before callbacks;mock T8b ABI calls serialize like backend api_mutex. The
existing guest entry assembly additionally preserves d8-d15 and FPCR/FPSR.
Explicit native yields retain backoff across HLE boundaries;short spin streaks
reset on HLE entry. That single policy correction is isolated in a1f22d9.

Validated contracts:
- Actual AArch64 guest launch on pthreads,distinct FS/TCB/contexts,TLS keys,
  callbacks depth3,64-bit joins,guest pthread_exit,64 explicit plus8 attribute
  detached lifecycles and spin/HLE-boundary backoff:3/3 processes PASS.
- Actual host pthread sema/mutex/cond/evf/equeue/join wake,contention,timeout,
  delete/reuse and TLS isolation:3/3 PASS;1200 protected increments/process.
- Register/SIMD/NZCV/FPCR/FPSR/quota4096/1000 and native ISB/escalation snapshots,
  reentry depth3,and expected negative mutations PASS.
-30 service controls,24 lock controls and IO402 checks/0 failures PASS.
-23 devkitA64 compilations (one repeated lift_sync configuration),all source
  hashes checked;0 MRS TPIDR_EL0 and0 prohibited instructions.

Game gate result (mock T8b,fastHLE ON,Tier2 OFF):
- cd3b1a0 control intentionally stopped at151.034s,flip1,to correct persistent
  native-yield backoff. This is not a completed gate or performance A/B.
- a1f22d9,taskset-c0:watchdog1200.289428s,flip2,130072818 blocks,
  54032483 fast calls,20 worker starts,0 competing QEMU. No IME.
-0 UNMAPPED/BAD_FREE/STACK_CHK/host or guest faults/unresolved HLE/native startup
  failures;one WAIT_REG_MEM timeout addr0x129e8438 at packet0x40d51234.
-No final VC_MOCK_SUMMARY was produced;zero observed mock violation messages
  does not establish clean backend completion. Blocks grew throughout while
  application display remained at2 flips. N-core gate was not started.

The root repeatedly calls sceKernelUsleep(0),guest return0xa47df4. Original
x86 disassembly shows a loop over virtual method+0x68 until nonzero. Read-only
live snapshots are saved in native-live-snapshot.json and root-context-snapshot.json.
The latter contains zero unused main CPU-context fields and is not a register
snapshot. Shared sync_changed broadcasts on every unlock and ignored semaphore
signal/wait counts were observed;neither is established as root cause. Request
independent investigation before another speculative full-game attempt.

Reproduce from /home/icasula/e1-step3b-native-threads with fresh output paths:

    python3 tests/native_guest/run.py /home/icasula/e1-step3b-evidence/native-policy
    python3 tests/native_waits/run.py /home/icasula/e1-step3b-evidence/native-primitives
    python3 tests/spin_yield/run_contract.py /home/icasula/e1-step3b-evidence/spin
    python3 tests/hle_reentry/run.py /home/icasula/e1-step3b-evidence/reentry-final /home/icasula/e1-step3a-evidence/game-gate/artifacts/out/codex-imports/final
    python3 tests/service_locks/run.py /home/icasula/e1-step3b-evidence/services --wait-free
    python3 tests/lift_sync/run.py /home/icasula/e1-step3b-evidence/locks --wait-free
    python3 tests/lift_sync/compile_switch.py /home/icasula/e1-step3b-evidence/sdk-subsystems
    python3 tests/service_locks/compile_switch.py /home/icasula/e1-step3b-evidence/sdk-policy
    python3 tests/native_guest/compile_switch.py /home/icasula/e1-step3b-evidence/sdk-native /home/icasula/e1-step3a-evidence/game-gate/artifacts/out/codex-imports/final
    python3 scripts/e2_t8b_gate_prepare.py /home/icasula/e1-step3a-evidence/game-gate /home/icasula/e1-step3b-evidence/game-gate
    python3 /home/icasula/e1-step3b-evidence/game-driver-policy.py

The saved gate driver injects ME1_NATIVE_THREADS=1 and taskset-c0 into the existing
bench runner,uses watchdog1200s,and runs N cores only after a clean1-core IME.
policy-rebuild-command.json records the exact rebuild after copying only the
updated lift_threads.c into the prepared bench. compiled-identity.json binds
source hashes,declared instrumentation overlays and executable hash. Gate result
JSON contains the complete QEMU argv and log SHA256. Other result manifests
contain compiler argv and object hashes. No guest objects regenerated.

Protected generator/backend files match52df22bb byte for byte. No integration
branch changes,binary.a/.nro changes,NRO build or FTP. Native Horizon execution
and native full-game completion remain unverified. No E1 background processes remain.
