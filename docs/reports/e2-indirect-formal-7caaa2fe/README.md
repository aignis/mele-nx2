# Indirect cache formal gate on 7caaa2fe

Base integration 7caaa2fec77c11e1d0f71ad183cfb0ac5e9e17cf; cherry-pick 2afc539b9aceba0d7d2cc82ff0ac9ccbf1e02aa1 as 764f161. No conflicts. The previous 150-second benchmark did not reach IME and is not treated as a formal gate.

Ext4 `/home/icasula/e2-indirect-formal-7caaa2fe`, built from this worktree using `e2_t8b_gate_prepare.py` and 466 objects from the previous formal gate. Its legacy build.json source_revision string is generic; actual source_root and cherry-pick above identify the input. Mock compile log explicitly enables `-DLIFT_INDIRECT_CACHE`; mock executable SHA256 f3db4d7ddf3b151b2361f9096c1c2599713ba10234db872c419c8236ceea7a93. QEMU gate through `e2_t8b_gate_run.py` and `e2_t8b_verify.py` PASS; IME 598.311892 s, flip 3221, submits/presents 3221/3221, zero errors and violations, no competing qemu PIDs. Full result and log SHA256 in qemu-result.json and qemu-verified.json; raw log on ext4.

`tests/arm64/indirect/run_cache.sh`: INDIRECT_CACHE_CONTRACT_PASS both without/with LIFT_INDIRECT_STATS. `e2_t8b_dispatch_run.py`: VC_DISPATCH_BOTH_MATCH, tier2 off/on. Windows QEMU-system bridge, shim and memory regressions PASS; reports alongside this file.

DevkitA64 assembly compiled with `-O2 -mcpu=cortex-a78c+crypto -mtp=soft -DLIFT_INDIRECT_CACHE` both without and with `-DLIFT_INDIRECT_STATS`. Disassembly examined for tpidr_el0/tpidr2_el0/gcspr_el0/cntvct_el0/axflag/xaflag: zero; only MRS/MSR NZCV is present. Object SHA256: f4d77892019afe560cdb7f6307873c61c6f12371c22198966643d321fe6255e7 (normal), 9ac5c06fdb14bfc0e0283602b752fd5cbdf0ad108174d38829ae8293e8eca4bc (stats). Full objects remain in the ext4 gate directory. No NRO built.
