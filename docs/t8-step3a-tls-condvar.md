# Step3a: owner TLS and predicate-based native waits

Base origin/e1/t8-step2-on-integration5f5dfbf0; implementation3648822.
This prepares native waits; no production native guest launcher is enabled.

Current slot, per-slot HLE depth and cooperative quota are OS-thread-local.
Cooperative fibers share their owner's TLS quota and keep separate depth entries
in that owner's array. Native owners bind unique reserved slots, so separate
OS threads never write each other's active index, HLE depth or quota.
`me1_threads_activate_main` initializes these fields on the actual entry thread;
initializing only on the UI thread would leave the new owner at its TLS default
quota of0xffffffff. The pthread contract explicitly tests this OS-thread crossing.

Spin loads TLS through existing guest_context.S's local-exec ABI: on Switch,
TPIDRRO_EL0 -> ThreadVars[504] -> TLS relocation; on Linux,AArch64 TPIDR_EL0.
The native-owner branch restores its frame then executes `yield; ret`, leaving
the quota and all guest registers/FP/flags untouched. Cooperative fast/slow
paths still share the C quota and guards. Architecture contracts include full
bytewise snapshots and mutation negatives. SDK readelf proves all four fields
are TLS symbols; executable-section scans reject hardware TLS reads on Switch.

`lift_thread_state.h` exposes slot bind/complete and nanosecond wait helpers.
Bind is restricted to fresh OS-thread entry, outside cooperative fiber/HLE
activations; it cannot attach a second OS owner to a running slot. Completion
retires observer state before publishing DONE/FREE, broadcasts to joiners,
then clears only the exiting owner's TLS. Native me1_thread_exit publishes
completion and calls pthread_exit/threadExit. Launcher/stack ownership stays3b.

Native wait predicates use the existing domain locks and LiftCond. Conditions
are initialized under their domain lock and retain stable storage across guest
handle recycling; waiters revalidate generations after every wake. Signals
and deletion wake waiters while holding that same lock. Shared domain conditions
may wake unrelated predicates; loops recheck rather than treating a wake as a token.
No runtime lock is retained across a native condition wait beyond the single
mutex atomically released/reacquired by LiftCond; lock-ledger contracts check it.

Domains: semaphores50, pthread mutex/cond50, eventflag50, equeue30 and joins60.
Condition waits release the simulated recursive guest mutex under sync50 before
sleeping and reacquire its saved recursion level on return, including timeout.
Sce timed waits use relative microseconds; POSIX timespec deadlines are converted
from the existing guest realtime epoch into one monotonic deadline. The tests
construct deadlines through the actual clock_gettime HLE, not host wall time.
Equeue native waits omit the cooperative 'no other runnable fiber' deadlock
shortcut. Clock-driven vblank sources retain a16.683334ms timed poll; other
events sleep until a real producer/deletion/timeout wake.

The default mode keeps the existing cooperative retry/yield limits. Native
waiting is selected only for explicitly attached OS owners; no environment
toggle changes production guest launching. Runtime/bare-only test consumers
without the optional capability provider remain cooperative.

Reproduce the host tests with tests/native_waits/run.py; detailed cases and
limits are in tests/native_waits/README.md. This does not validate concurrent
Vulkan/guest execution or Horizon hardware. The442 unaligned-memory smoke test
remains outstanding before enabling native guest execution. No NRO/FTP.
