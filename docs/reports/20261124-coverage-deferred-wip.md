# COVERAGE producers deferred by decision 621

Work in progress, outside NRO 10. Base: accepted f50dad55.
NRO 10 remains bc421788 telemetry plus f50dad55 GC; this branch is not an input.

Preserved unvalidated producers in t8_gc_coverage_overlay.py and t8_gc_coverage.h:
observed VMA dedicated flag, image allocation/release and texture lifecycle/roles,
pipeline uses_dma/exposure, recent-clean age buckets and post-destruction buffer
allocation release correlated with logical GC. Existing selection limit unchanged.
Kinds 16..23 and draft decoder/verifier are provisional; no contract acceptance.
The query proposal was vmaGetAllocationInfo2().dedicatedMemory; no E2 agreement
or source binding is claimed. No VMA counter writer was added.

Last bank: /home/icasula/e3-gc-coverage-20261124c, clang++-19/libc++ on ext4.
At freeze inspection it was compiling vk_presenter. Before the stop command
reached it, the runner had already exited 0: compile/link and normal/quota/allomit
commands completed. Their logs and generated traces remain in that directory.
The new coverage verifier was NOT run; no coverage validation or acceptance is
claimed. No further run or compile was launched after the freeze.
Earlier attempts and logs remain in /home/icasula/e3-gc-coverage-20261124[b].
Do not resume compilation or optional counters until explicitly requested.

Tracked base scripts altered only for this deferred experiment:
t8_prepare_overlay.py, t8_gc_submit_test.py, t8_gc_lru_stop_verify.py.
E1 fixtures and E2 worktree were not modified. Preexisting generated src/include,
cache-identity.json and switch-host-bridges.patch remain untracked and excluded.
