# Force General ShaderWrite overlay (#5047)

Base: 4c3aa21d; backport source: shadPS4 965c97c8 (#5047), with #5092 excluded.

The generator is scripts/t8_prepare_overlay.py; it applies the access-mask change in both generated k_rasterizer.cpp copies. The generated overlay was checked for exactly 2 occurrences of the complete image.binding.is_target/eShaderWrite expression. Cache identity is recorded in erification.json, so this change invalidates the overlay/cache identity while preserving the existing dirty-check, drain, D1 persistent-cache rename, O2/SRT pipeline.

The direct Image::GetBarriers regression in 
enderer/switch_videocore/tests/dirty_scanner_regressions.cpp passed: two successive General + ShaderRead|ShaderWrite requests produce General-to-General ShaderWrite barriers at ComputeShader stages; the old read-only mask remains empty and is_target remains set. Full dirty-scanner regressions passed, including all existing cases and the new case.

The four-frame Bink replay passed with zero dirty anomaly counters. Frame 1 is bit-exact against the upstream capture. The existing fresh-single-frame frame-2 comparison is recorded (not a gate) in erification.json.

Switch 2 archive build passed with 185 members, -O2 -mno-outline-atomics -mtp=soft, and whole-archive link. 	8b_audit_switch_tls.py --require-clean reports 0 hardware TLS references (MRS TPIDR_EL0) and 0 forbidden instructions. Archive bytes/SHA and changed-member manifest are in erification.json.

Reproduce with python3 scripts/t8b_build_dirty_scanner.py <empty-build-directory>. No NRO was built and integration/me1 was not modified.
