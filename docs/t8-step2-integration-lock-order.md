# Step2a/2b on synchronous T8b

Base c005d38b; imported accepted 651f3687 after its Step1 ancestor. Guest
execution remains on the cooperative scheduler; this does not enable native guest threads.

Bridge now uses LiftMutex rank5, strictly before render10, PM4 20, equeue30,
VideoOut40, services50/FD51, threads60, heap70 and logging80. stop holds bridge5
while detaching the sink through render10. render_flip snapshots under render10
and releases it before the sink acquires bridge5. No render-to-bridge edge is held.
The sink and synchronous submit contain no guest callbacks or scheduler yields.
Backend API mutexes remain internal to synchronous T8b; no native guest concurrency is claimed.

VideoOut register/change copy addresses, indices and attributes before releasing
VideoOut40 for backend calls, and reacquire only after callbacks finish. The
mock reenters the real VideoOut getter, checking unlocked entry and local arrays.

All heap entrypoints including fast calloc/realloc use heap70. Each invocation
records at most two notification ranges on its own stack, publishes the top with
release semantics and unlocks before flushing. Allocator failures/zero-size semantics
and GPU-range filtering are retained. No activation pointer is global or TLS.
Empty notification batches permit the existing VO40 -> heap70 label allocation;
nonempty callbacks assert no retained lock. Negative contract retains heap70 during
flush and must abort. Heap stress includes fast calloc/realloc and published-top reads.

Reproduction: tests/lift_sync/run.py, tests/service_locks/run.py,
tests/hle_reentry/run.py, tests/e2_videocore_bridge/run_requirements.sh and
tests/{lift_sync,service_locks}/compile_switch.py. Raw commands/results and game
gate are recorded separately with final source identity. No NRO/FTP performed.
