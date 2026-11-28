E1 integration contract

Compile capability.c with the recipe in build.py and include capability.h from the
caller. The module is self-contained and uses libnx; no runtime files, configuration,
NPDM, NRO or profiler are changed by this delivery. Run tc_switch_probe once before
the guest starts, from one caller with ordinary scheduling and no locks held.
It creates its own helper; there is no API accepting the main/guest thread handle.
No reference to g_main_os_handle exists.

Persist every TcReport field in the caller's normal diagnostic log. hint_pause and
hint_context record envIsSyscallHinted(0x32/0x33): these are loader availability
hints, not proof of kernel permission. Actual permission/capability is evidenced
only by operation Result values and successful recovery. Attempt flags distinguish
an uncalled SVC from Result zero. create_rc/start_rc/cleanup_rc cover lifecycle.
InfoType_IsSvcPermitted is not used: the installed libnx documents it as usable
only with svcSynchronizePreemptionState.

Protocol: establish heartbeat progress; pause helper; read context; always attempt
resume once after successful pause, even if reading failed; require fresh heartbeat
progress after resume. Only complete success including cleanup returns TC_PASS
and profiler_eligible=true. The module never enables a profiler. E1 must keep it
disabled on every other status. A read Result zero does not guarantee every
register is populated (libnx documents syscall-context limitations).

Heartbeat and stop are lock-free atomics; helper holds no shared locks. Each poll
sleeps 1 ms, with 250 iterations per progress check. Scheduler delays can produce
a conservative failure. Cleanup waits at most 250 ms in the kernel. A failed
resume retains helper/stack/context in static storage, without joining or freeing
potentially live/paused resources. A failed cleanup also retains resources.
Subsequent calls return TC_BUSY; there is no automatic retry or forced termination.
This deliberate retention lasts until process exit and is a diagnostic failure,
not permission to continue profiling. Read/pause/resume Result fields survive a
cleanup failure even if status becomes TC_CLEANUP_FAILED.

Run build.py --out /absolute/output to execute seven host protocol cases and
compile capability.o with libnx headers/devkitA64. Cases cover success, pause
failure, read failure with resume, resume failure, simultaneous read/resume
failure, initial stalled heartbeat, and stalled heartbeat after resume.
Mocks validate protocol only; object compilation validates the Switch interface.
Neither is a real Horizon/console capability test. E1 must log a physical run
before treating this capability as accredited. No NRO or FTP is part of delivery.
