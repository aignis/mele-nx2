T895: Linux main-thread CPU sampler (prepared, not validated)

Base: 66bf46f4. Bank only; no runtime/game optimizations or Switch changes.
Do not run the commands below until the orchestrator releases T894.
No timer semantics, CPU attribution, or optimization choice is established yet.

Implementation

- Main creates CLOCK_THREAD_CPUTIME_ID / SIGEV_THREAD_ID with its Linux gettid.
  Its timer remains disarmed until the local flip marker finishes flip 30;
  it is disarmed before the flip 330 marker. Wrong-owner callbacks fail closed.
- Link wrapper intercepts the existing T886 marker, including FAST_HLE; original
  marker and guest/corpus objects remain intact. Only main.o is rebuilt.
- CLOCK_THREAD_CPUTIME_ID accounts Linux guest-thread CPU under QEMU: it is
  neither guest cycles nor process-wide CPU and excludes descheduled time.
  Actual QEMU support and semantics remain an explicit gate, with no fallback.
- SIGALRM handler uses the interrupted AArch64 ucontext. It preserves errno,
  writes exactly one T889 64-byte record (seq, tid, signed slot, pc, x19/x26/
  x27/x28), uses signal-safe write/gettid and the existing slot accessor;
  no allocation, stdio, locks, guest-memory reads, or external wall sender.
- Separate JSONL records clock, metric, period 10 ms CPU, TID, boundaries,
  CPU delta, delivered samples, si_overrun, pending expirations drained at
  disarm, write errors/errno, foreign signals and saturated counter errors.
  Pending signal draining happens with SIGALRM blocked, before timer deletion.
  Sequence counts attempts; a short write is fatal to analysis, not retried.
- Captures are finite single windows. Setup errors exit 2. Missing final JSONL
  disarm is an incomplete capture, never accepted as a successful profile.

Validation after release (serial, under the bank lock)

1. Run python3 tests/t895_sample/controls.py --release-t894.
   This compiles only the standalone AArch64 control and runs it in QEMU.
   The same collector must create, arm and disarm locally; unsupported syscalls
   fail the gate. Preserve commands, stdout/stderr, raw records and metadata.
2. Sleep for 2 seconds: <10 ms main CPU and zero records/expirations.
   A different worker burns 2 seconds of its own CPU while main joins:
   again <10 ms main CPU, zero records/expirations. No signals are injected.
3. Fixed xorshift work, identical iterations/checksum OFF/ON. Each ON window
   must cover >=10 seconds main CPU; increase --iterations if necessary.
   Compare delivered + overruns + drained + drained_overruns against
   delta CLOCK_THREAD_CPUTIME_ID / 10 ms: relative error <=5%.
   No wrong TID/slot, malformed record, foreign signal or write/counter error.
   PC aligned/nonzero, sequence consecutive. Reject overruns for PC profiling.
4. Discard warm-up OFF/ON then >=5 paired repetitions (default 7), alternating
   OFF/ON order. Median paired CPU and wall overhead must each be <=2%.
   Preserve all pair ratios; unstable results need investigation, not a gain
   claim. Timing includes sampler setup/teardown in both measurements; OFF
   executes the same control and work with the sampler disabled.
5. Only after controls PASS: python3 tests/t895_sample/build.py --release-t894
   then python3 tests/t895_sample/run.py --release-t894. The runner requires
   controls PASS, keeps T886 GDB PC/TID checks and two flip30->330 windows,
   and sends no periodic signals. Raw ABI remains usable by T886 analyzers
   after selecting the new output directory. Verify maps/ELF identity again.
6. Existing T886 wall samples remain wall samples. New profiles may only be
   interpreted as CPU samples after local timer gates pass under QEMU.
   Work equivalence of the game bank remains separately unproven.

Prepared during T894: source inspection and Python syntax/whitespace only.
No C compilation, QEMU, game capture or performance test is authorized yet.
