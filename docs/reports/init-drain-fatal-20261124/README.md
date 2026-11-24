# Failed-init drain ownership correction, 2026-11-24

Focused delta over the existing metrics commit [3ee9fa61](https://github.com/aignis/mele-nx2/commit/3ee9fa61565de481030cd969b7f88bb0a7958aa0), correcting the init error path left by [9957a150](https://github.com/aignis/mele-nx2/commit/9957a150db0b154669ceb128f272eafd429af95f). Only backend init behavior and dedicated tests/evidence are changed. No new telemetry counters, documentation promotion, library or NRO are included.

## Ownership and failure policy

The local Context owner now exists outside the initialization try scope. An exception can reach error handling without automatically destroying the Context or callback destinations. The global Context is published only after all fallible setup, including invalidation/snapshot setup; a late setup error cannot leave an initialized global owner pointing into an arena that has been cleared.

If the initial Context::drain failed, `faulted` establishes that quiescence was not proved. Do not retry a failed drain. Release the local owner without running destructors, record drain_failed/resources_abandoned, unlock api_mutex, persist the existing fatal record and abort. Arena cleanup and ordinary logging are not entered. The existing dedicated fatal sink writes the full record and fsyncs before the actual abort.

For an error before the initial drain, independently attempt Context::drain before deciding ownership. A successful cleanup drain permits destruction and arena cleanup with -EIO. A failed cleanup drain follows the same abandonment/fatal path. Both standard and unknown initialization exceptions are covered. No pending callback is allowed to outlive destruction of its Context or arena. There is no new timeout/watchdog for a genuinely hung GPU or callback.

## Host verification

```
python3 tests/e2_callback_drain/init_run.py out/init-drain-fatal-20261124-final
python3 tests/e2_callback_drain/run.py out/callback-drain-init-compat-20261124
```

The dedicated fixture compiles the actual lift_vc_init and Context::drain bodies, the actual generated scheduler callback methods and enqueue functions, plus the unchanged production C profile integration and session writer. CP/GPU/window objects are simulated. Output directories must be new. The generated scheduler tree is the previously pinned out/callback-drain-build-20261124, checked against the overlay method strings before compiling. Exact commands and source hashes are archived.

Both O2 and ASan/UBSan (including C objects) PASS six modes:

0. Initialization blocks with a priority copy already extracted and running. It returns only after release and correct guest bytes, without early Context destruction or arena clearing.
1. CP stops with incomplete work during initial drain, while the priority copy remains retained. Actual SIGABRT occurs after fatal persistence; no callback release is performed.
2. Standard pre-drain submit exception; cleanup drain fails on incomplete CP with the priority retained, then the same fatal policy.
3. Unknown pre-drain submit exception; same cleanup failure/fatal policy.
4. Recoverable construction failure, no pending callbacks: drain completes before Context destruction and arena cleanup, returning -EIO.
5. Error after initial drain but before global publication: drain completes and no global Context remains after safe cleanup.

For fatal modes, the wrapper around the production append_fatal call asserts: Context destructor count zero, arena cleanup count zero, arena still live, priority queue empty while its callback remains running, guest bytes not yet copied, and api_mutex obtainable from another thread. It then calls the real writer and verifies that fsync has completed. Saved fatal logs contain build/run/monotonic tick and drain_failed=1/abandoned=1; no RUN_END appears because abort does not run atexit. The wrapper does not replace abort with an exception.

Negative control substitutes the actual 9957a150 lift_vc_init body with the same current drain/scheduler fixture. The instrumented Context destructor detects destruction while its priority callback is retained and aborts immediately, before fatal persistence. This is a positive detection of the old ownership defect, not a timeout. The destructor guard instruments the fake Context; actual Vulkan destructors and Horizon are not executed.

Existing callback-drain modes 0..8 and both negative controls also PASS (normal callbacks, retained normal/priority, guest bytes, zero GC victims, stopped CP, self-drain rejection, callback failure and backend shutdown).

## Compile and scope

backend.cpp compiles with the recorded devkitA64 O2 flags against the composed callback/metrics headers. Switch compiler command, object/source SHA-256 and disassembly counts are archived. ISA PASS: zero MRS TPIDR_EL0 and zero TPIDR2_EL0, GCSPR_EL0, CNTVCT_EL0, AXFLAG, XAFLAG occurrences.

No actual GPU/console run, library reconstruction or NRO link is claimed. No E3 overlay, selection policy, integration/me1 or Windows root file is changed. This focused init correction is delivered for independent review before further telemetry or documentation work.

Evidence refresh: the Python driver was normalized to the LF representation stored by Git and the complete six-mode O2/ASan/UBSan suite plus negative control rerun in the final output directory. Production source and its audited Switch object are unchanged. source-hashes.json matches both worktree bytes and committed source blobs.
