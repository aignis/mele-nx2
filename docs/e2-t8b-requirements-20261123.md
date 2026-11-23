# T8b Switch 2 requirements and verification

The bridge invalidation helper intersects writes with `[0x40000000,0xe0000000)`;
wholly external writes are dropped, and the shared heap notification helpers
remain in place. The CPU heap occupies a filtered region, so its earlier tests
now expect zero backend calls. `MEMTRACE` defaults to zero for videocore, with
the explicit override retained. Shutdown stops the bridge before log flush.
VideoOut logs registration results, forwards changed attributes for each slot,
ignores flip index -1 in the sink, and accepts zero submit pairs with null arrays.

AArch64/QEMU unit tests: `bash tests/e2_videocore_bridge/run_requirements.sh
/home/icasula/e2-t8b-requirements-evidence-r2/unit` (choose a new directory).
Filter boundaries and partial overlaps, empty submit, blank flip, backend error
logging, attribute propagation and 49/49 VideoOut checks passed. MEMTRACE
defaults/override and shutdown-before-flush ordering were also checked.

ME1 gate: `python3 scripts/e2_t8b_requirements_all.py
/home/icasula/e1-spin-fastpath/integration-gate/bank
/tmp/e2-t8b-requirements-gate-r2 /home/icasula/e2-t8b-requirements-evidence-r2`;
`python3 scripts/e2_t8b_verify.py /home/icasula/e2-t8b-requirements-evidence-r2/gate`.
Use new paths for a rerun. IME: 566.694 seconds, flip 3225, 3225 submits and
presents, 498049 GPU-range invalidations forwarded, 43805476 wholly external
invalidations filtered, maximum one pair, zero violations and error markers.
The actual HLE/fast trampoline heap tests each filtered five notifications.
The separate objdump scan ran concurrently, so elapsed time is not comparable
to an uncontended benchmark. The mock executes no GPU work.

Switch 2 build: `python3 scripts/e2_t8b_switch_verify.py
/home/icasula/e2-t8b-switch2-verify-r3 --gc`. The accepted backend archive
SHA-256 was `20693095f1ebafa265c2b83dd8a79ad9a869e28f8a8d892e06dd4ee7c54e397e`.
The initial link with `--no-gc-sections` failed with unresolved Rust/Mesa and
POSIX symbols; the isolated verification uses `--gc-sections` as in E3's
standalone bank. It must not be promoted without reviewing that link policy.
The local NRO is verification-only: decision #448 still requires removing the
backend's per-invalidation drain before a console candidate, and no FTP or
hardware execution occurred.

The verification NRO is 182411320 bytes, SHA-256
`606a2192e28ffb65470e2888c1b1ad587c754114f5886b8a3ebfa61cde12e816`;
`check_nro.py` passed. All six backend ABI entries are strong `T` symbols.
All 75320 functions declared in the generated dispatch table remain defined.
The patched ELF's executable sections were scanned with AArch64 objdump:
zero axflag, xaflag, cntvct_el0, gcspr_el0 and tpidr2_el0. See the JSON
verification result and `/home/icasula/e2-t8b-switch2-verify-r3` for logs.
