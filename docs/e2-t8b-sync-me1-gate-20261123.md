# T8b synchronous ME1 host gate

Integration baseline 96be21b4 plus d7db31f1, with the host-only mock and
dispatcher test in this branch. The AArch64 host binary with the default
backend disabled linked successfully; `aarch64-linux-gnu-nm -u` was empty.
Its SHA-256 was `0d07016bd3e5f3adb37359bce8825f4202e09b5bd5ffc47f74ee5d0e58bca890`.

`ME1_FAST_HLE=1 ME1_FAST_TIER2=0/1` exercised actual imported PLT entries,
the real generated trampoline, `host_shim_hit` and T8b with the mock. Both
produced the same five ordered invalidations; fast counters were 0/0 and
4 realloc/3 calloc respectively. The invalid realloc intentionally logs
`LIFT_HEAP_BAD_REALLOC`. No duplicate invalidations were observed.

The complete mock-enabled ME1 binary reached internal IME in 555.828 s,
flip 3239, with 3239 submits, 3239 presents, 44,295,491 invalidations,
at most one pair per submit and zero mock violations. UNMAPPED, BAD_FREE,
STACK_CHK and STALL were all zero; no other QEMU process was observed.
The mock validates ordering and ranges but does not execute GPU work.
The mock bridge is stopped immediately before the IME marker so its shutdown
and counters are captured before the gate stops QEMU. Actual Vulkan and
Switch execution are outside this gate.

Reproduce from WSL, with the accepted corpus bank present and no concurrent
QEMU (the runner waits for the bank):

```
python3 scripts/e2_t8b_all.py /home/icasula/e1-spin-fastpath/integration-gate/bank /tmp/e2-t8b-sync-me1-gate-r2 /home/icasula/e2-t8b-gate-evidence-r2
python3 scripts/e2_t8b_verify.py /home/icasula/e2-t8b-gate-evidence-r2
aarch64-linux-gnu-nm -u /tmp/e2-t8b-sync-me1-gate-r2/build/lift-host
```

Choose new output paths when repeating. The runner keeps WSL alive while
using `/tmp` and copies logs, results and binary hashes to the evidence path
before exiting. The exact QEMU command is in the persisted result JSON.
