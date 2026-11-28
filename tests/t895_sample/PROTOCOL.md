T895: Linux main-thread CPU sampler (prepared, not validated)

Base: 66bf46f4. Bank only; no runtime/game optimizations or Switch changes.
Do not run the commands below until the orchestrator releases T894.
Validate local timer semantics before CPU attribution. No optimization choice
is part of this task; captured PC coverage may be incomplete when overruns occur.

Implementation

- Main creates CLOCK_THREAD_CPUTIME_ID / SIGEV_THREAD_ID with its Linux gettid.
  The flip producer (observed slot 15) publishes boundaries 30/330 with
  release/acquire synchronization. Main acknowledges them at ordinary HLE
  entry/exit checkpoints, then arms/disarms its own timer. Acknowledgments
  record producer and main TID/slot and publication/acknowledgment wall times;
  start/end CPU clocks delimit the actual sampled window. This is an
  acknowledged main window, not an exact simultaneous flip boundary.
  A missed start or missing final main acknowledgment fails closed.
- Link wrapper intercepts the existing T886 marker, including FAST_HLE; original
  marker and guest/corpus objects remain intact. Diagnostic main.o and perturb.o are rebuilt; original objects stay intact.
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
2. First validate accumulated expirations: the blocked control masks SIGALRM
   while burning >=10 s main CPU, then unmasks. Require SI_TIMER, correct
   payload/TID/slot/PC, positive si_overrun, and accounted expirations within
   5% of CPU delta / period. Missing si_overrun fails; QEMU generic siginfo
   conversion must not silently turn lost expirations into valid samples.
   Sleep for 2 seconds: <10 ms main CPU and zero records/expirations.
   A different worker burns 2 seconds of its own CPU while main joins:
   again <10 ms main CPU, zero records/expirations. No signals are injected.
3. Fixed xorshift work, identical iterations/checksum OFF/ON. Each ON window
   must cover >=10 seconds main CPU; increase --iterations if necessary.
   Compare delivered + overruns + drained + drained_overruns against
   delta CLOCK_THREAD_CPUTIME_ID / 10 ms: relative error <=5%.
   No wrong TID/slot, malformed record, foreign signal or write/counter error.
   PC aligned/nonzero, sequence consecutive. Record every overrun; accounting includes coalesced expirations, but they
   carry no recovered PC. Mark PC coverage incomplete when overruns occur.
4. Discard warm-up OFF/ON then >=5 paired repetitions (default 7), alternating
   OFF/ON order. Median paired CPU and wall overhead must each be <=2%.
   Preserve all pair ratios; unstable results need investigation, not a gain
   claim. Timing includes sampler setup/teardown in both measurements; OFF
   executes the same control and work with the sampler disabled.
5. Only after controls PASS: python3 tests/t895_sample/build.py --release-t894
   then python3 tests/t895_sample/run.py --release-t894. The runner requires
   controls PASS, keeps T886 GDB PC/TID checks and two flip30->330 windows,
   and sends no periodic signals. Both windows require the complete sequence
   created/ack30/armed/ack330/disarmed, >=10 s main CPU, and the same 5%
   expiration count gate; the runner waits for the final acknowledgment
   instead of terminating merely because slot 15 printed flip 330. Raw ABI remains usable by T886 analyzers
   after selecting the new output directory. Verify maps/ELF identity again.
6. Game overhead is a separate, still unimplemented/unvalidated paired gate;
   synthetic control PASS cannot establish it. Before accepting game profiles,
   prepare an OFF mode that retains the same boundary publication and main
   acknowledgments and reads the same start/end main CPU clocks, without
   timer creation or sample writes. After warm-up, run >=7 paired captures
   alternating OFF/ON and ON/OFF without GDB or debugger stops. Retain actual
   acknowledged boundaries and require equivalent flips/submits/guest work,
   input policy and configuration. Compare paired main CPU per flip, require
   median overhead <=2%, and report all ratios, wall per flip and dispersion
   (IQR/range). If work differs, report that the overhead is unestablished.
   GDB runs above only establish PC/TID identity; they cannot measure overhead.
7. Existing T886 wall samples remain wall samples. New profiles may only be
   interpreted as CPU samples after local timer gates pass under QEMU.
   Work equivalence of the game bank remains separately unproven.

Originally prepared during T894 with source checks only. T901 subsequently
released the window for compilation/controls/capture. Run seal.py after capture
to verify GDB ucontext PC/x28 against the first record and seal hashes.
Control status PASS describes timer semantics; synthetic_overhead_pass records
the independent synthetic overhead outcome. Neither establishes game overhead.
Use controls.py --resume only for the exact unchanged 38cbfc97 collector and
control; it revalidates existing artifacts and executes only missing cases.

Storage rule #702: check C: before/after each heavy operation and periodically
while it runs. If free space is below 20 GB, stop starting builds/captures;
preserve active candidates/evidence/protected resources. Any cleanup must be
limited to unused regenerable files. T894 remains paused regardless of space.

T905 no-debugger coverage protocol

Run tests/t905_sample/coverage.py --release-t894 after reserving the bank via
its shared flock. It uses T901's exact ELF for 10 ms, with two independently
warmed flip30-to-330 windows and no debugger argument/process. If either
window loses more than 1%, it compiles only main.o with a 50 ms macro override
and reuses the original diagnostic perturb.o and all runtime/corpus objects.
The handler and 64-byte record are unchanged. Both CPU count (<=5% error) and
coverage (<=1% loss) are recorded independently. Known losses include overruns
and drained expirations; conservative coverage also includes unaccounted whole
periods inferred from the main CPU clock. This is expiration coverage, not a
claim that all game functions or all CPU execution domains are sampled fairly.
PCs outside .text are retained: .plt and mapped non-ELF code must not be dropped
or charged to guessed functions. Only aligned nonzero AArch64 ucontext PCs and
correct main TID/slot are required by the raw-record validator.
The first complete acquisition can be revalidated with --resume; partial
captures must not be promoted to successful windows. Keep all period trials,
including failures. seal.py adds artifact hashes and T899 gate observations.
Storage is checked before/after captures/builds and every 15 seconds while
capturing; a result below 20 GB terminates this serial batch, preserving output.
Game overhead remains a separate gate requiring T899 equivalence, warm-up,
OFF/ON and ON/OFF pairs without GDB, median CPU/flip overhead <=2%, wall/flip
and dispersion. Coverage alone does not establish that gate or authorize any
optimization or attribution of CPU time to missing PCs.
