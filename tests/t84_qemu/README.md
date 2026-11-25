T84 is a bench-only seeded QEMU stability battery for milestone #17.

The initial reference is the accepted 09 formal CPU/runtime binary, SHA-256
e06d844d2a2e4e307fe7263889fc1f5176f19431b85140f2f98aaa6e95ed6800.
`build.py` must reproduce that ELF byte-for-byte from its existing 466 corpus
objects and runtime objects before linking three additional wrappers. It never
edits those sources, the game corpus, a renderer library, or an NRO.

The wrappers use the recorded seed and event sequence to insert sched_yield or
1?201 microsecond delays at HLE/guest-lock and direct host mutex boundaries.
A bench-only atomic gate serializes the decision, released before the real HLE
(which may switch cooperative fibers). The PRNG is deterministic by event order;
it does not claim to make OS scheduling deterministic. T84_ROLE associates actual
Linux TIDs, guest slots and sampled CPUs. /proc task samples include CPU and user/
system ticks; unidentified QEMU helper threads are explicitly not called guest.

`run.py` holds /home/icasula/qemu-bank.lock, runs seeds sequentially, refuses an
already-running QEMU and fails a run if another bank appears. Coordinate that
reservation with E1. Five distinct seeds are mandatory except for the injected
negative control. Other variants require the same seeds, CPU set and image to
compare their IME times, flips and crashes against the 09 summary via --baseline.

Example (all arguments must use absolute /home paths):
python3 -B tests/t84_qemu/build.py --reference /home/icasula/e2-09-qemu-gate-20261124 --out /home/icasula/<new-build-directory>
python3 -u -B tests/t84_qemu/run.py --build /home/icasula/<new-build-directory>/build.json --out /home/icasula/<new-run-directory> --variant 09

The watchdog consumes complete new E2_PROGRESS lines only. Heartbeats, repeated
old tails and CPU samples do not count as guest progress. After 120 seconds with
no new blocks or flips it interrupts GDB, saves all translated OS-thread
backtraces and every live cooperative-fiber saved context/raw stack, and only
then terminates QEMU. --hang-at 128 injects a real HLE-boundary hang; a passing
negative control still reports the run itself FAIL with its seed and stacks.
After capture, a labeled, intentional SIGKILL ends QEMU (the detached stub can
retain SIGINT filtering); this controlled stop is not a guest crash.
The complete run needs IME, completed stack capture, attributed
guest threads, no crash signatures and no competing QEMU processes.

Scope: real 466-object AArch64 guest corpus and CPU/HLE runtime with the existing
VC mock/Oodle bench. These results do not run NVK, Horizon affinity SVCs or the
Switch renderer, and are not menu FPS measurements. Native coordination still
requires T65/T37 before target composition.

Completed baseline: see evidence/result.json and evidence/09-five-seeds/summary.json.
The five seeds reached IME; raw and compressed log SHA-256 values, attributed
thread CPUs, final stacks and the verified 120-second negative control are
versioned alongside those results. Window release is audited in
 evidence/window-release.json (E3 T96, then E1 T95). release.py verifies owner,
completed summary, absent owner process and exclusive flock before clearing
metadata and unlocking; it never unlinks the shared lock inode.
