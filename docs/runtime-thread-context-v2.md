# Bind scheduler main CPU on the guest OS thread

`lift_arena_init_state` calls `me1_threads_init` on the UI OS thread.
`runtime_thread` then calls `call_guest_prologue` on a new OS thread. TLS v2 does
not migrate: previously its first guest entry used the per-thread fallback,
while the first fiber return installed the scheduler `g_main_cpu`. State and
identity therefore changed at the first yield. The single-thread sequence in
`runtime/bare/pd3_entry.c:692` does not have this handoff.

Reuse the initialization activation as `me1_threads_activate_main` in
`lift_threads.c`. Call it immediately before the production prologue. This binds
the already initialized `g_main_cpu` and does not reset any guest state or
change the guest FS numeric slot. Only the runtime OS thread runs this scheduler;
this does not enable two concurrent guest scheduler owners.

Regression `scripts/check_runtime_thread_context.py` includes the production
`runtime_lift.c` body and passes its actual static `runtime_thread` directly to
libnx `threadCreate`, with the same priority/stack settings. Scheduler init stays
on UI main. Actual runtime objects implement TLS, prologue and fiber switching.
The guest entry/fiber are explicit ASM test adapters; telemetry sinks print;
unexpected HLE/external dispatch abort rather than return a success value.
No guest corpus is represented as executed by this focused regression.

Evidence: `out/pfof-runtime-thread-v4` (root project). `results.json` records
commands, reports and hashes; `provenance.json` also archives the linked runtime
objects and source identities. Fixed:22 checks/0 failures. Same production body
with only activation omitted:22 checks/6 failures. Both use distinct UI/runtime
OS thread IDs, enter through real `call_guest_prologue`, perform one fiber
roundtrip, and finish the production entry. Failures detect wrong initial owner,
ASM accessor, incoming NZCV, side flags/MXCSR and identity change after yield.
NRO/ELF static checks pass for both. Hosrun/QEMU is not Horizon.

```sh
source /opt/devkitpro/devkita64.sh
export DEVKITPRO=/opt/devkitpro
cd /mnt/v/masseffect/me1-sw2/out/wt-job-memory
python3 scripts/check_runtime_thread_context.py --out ../NEW-runtime-thread --hosrun /tmp/me1-hos-build/src/hosrun
```

Earlier harness build attempts are preserved separately in `pfof-runtime-thread`,
`-v2`, `-v3` (external build-directory convention, missing fixture diagnostics,
and missing NACP respectively). No failed harness run is counted as a positive.
The delivered directed NRO remains byte-identical at SHA256
`1a91b093e7d9f1442c2b6dd988495dc90de0805b6e89d139f5d7d7c2c56839d2`.
Its prior PASS is not evidence for this entry path. No transfer or promotion.

Whole-corpus evaluation remains pending the separate executed SkipFlags bank,
liveness-on/off counts and guarded real-object links with explicit CPU ABI.
Runtime/corpus must be accepted together. Historical candidates stay blocked.
