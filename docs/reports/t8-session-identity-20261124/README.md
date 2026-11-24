# Session identity instrumentation

Scope: existing 08 worktree after candidate `b541b979`; this delta is NOT part of that NRO. No `runtime_lift.c`, audio, backend, GC, exception handler or integration branch changes.

The outer Makefile generates a fresh 128-bit build ID header on every build and forces `lift_nro_io.o` to rebuild; after NRO creation it emits a sidecar `.build.json` with that ID and SHA-256/size of the NRO and matching patched ELF. An ID is an identifier, not an embedded hash of its own artifact. The existing 08 binary remains SHA-256 `085d51664b84d5f83ce440089281e32b2bfeb67865035ff08341e9086d7023bf` and was not rebuilt.

At `lift_log_open_sd`, regardless of diagnostic state, 128 random bits from libounce identify the run. `RUN_BEGIN` is appended and fsynced in the existing target `.partial` and, for videocore, `sdmc:/me1/t8-upstream.log`; when diagnostics opens the existing target `.log`, that log receives the same marker. Normal C `atexit` appends `RUN_END` with the same build/run IDs. An abrupt `_exit`, abort or power loss leaves no RUN_END. RUN_END only means the C exit callback ran; it does not claim game success. Failed marker writes emit a debug message at startup; storage errors can still leave incomplete records. No per-block IO or exception-handler operations were added.

`host-tests.log` runs the real `lift_log_open_sd` and `lift_session.c` against Switch API stubs, with diagnostics disabled: two distinct sessions share IDs across both logs; normal exit has RUN_END, `_exit` does not. The helper test additionally exercises the optional diagnostic log and preserves previous contents. It does not validate libounce filesystem behaviour or console power loss.

`recipe-test.json` and `recipe-build.log` record two devkitA64 object-only builds with distinct IDs, verified embedded in the recompiled real `lift_nro_io.o`; MRS TPIDR_EL0/other forbidden audit is zero. The manifest test binds the generated ID to a real devkitA64 relocatable object and a deliberately fake NRO fixture; no new real NRO was built. `tests/e2_audio/run.sh` PASS. Hardware review remains pending.
