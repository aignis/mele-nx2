# T8b synchronous submission

This supersedes the asynchronous FIFO and frame accumulation described in
`t8b-paired-submit-contract.md`. Each recognized GNM submit validates and
copies its own pairs, then calls `lift_vc_submit_gfx` before the HLE handler.
The backend must return only after command processing and GPU accesses drain;
the E3 backend's per-pair `drain` is the required contract. A backend or
capture failure returns -1 to the guest without running the HLE. Submit-and-flip
then runs its normal handler; the render sink presents only at the flip.
Earlier successful submissions are not rolled back after a later failure.

The runtime uses one OS thread for guest execution and cooperative fibers.
The capture and synchronous backend call run inside `host_shim_hit`'s HLE
guard, without an explicit fiber yield; backend code must not call a guest
callback or yield the guest scheduler. The sampler and UI threads were checked:
they do not execute guest code or write guest resource memory during this path.
The bridge mutex serializes submit, present and shutdown. This argument does
not cover a future multicore guest runtime, asynchronous host writers, or
guest-dependent GPU waits: these require a new synchronization design.

Run `bash tests/e2_videocore_bridge/run_sync.sh
/home/icasula/e2-t7d/tier2-final /home/icasula/e2-t7d/sync-tests` in WSL.
The scheduler test links the existing Tier2 AArch64 scheduler objects and
checks an actual runnable fiber while repeatedly ticking quota inside submit.
The heap test selects entry points in the harness, not the real dispatcher.
The older FIFO and frame-staging tests document the superseded design and do
not validate this mode. Real Vulkan execution and hardware remain untested.
