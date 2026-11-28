T899 harness producer; T898 window required for compilation/QEMU

Prepared source only until the orchestrator releases T898 heavy activity.
Runtime sources and E1 HOST_SAMPLE collector remain untouched.
build72.py compiles capture.c and links --wrap for me1_diag_block,
me1_gnm_dispatch and me1_io_hle. observe.c calls t899_flip for the existing
actual FAST_HLE flip marker. Capture is opt-in with QEMU -E T899_CAPTURE=1.

The principal is accredited by its own dispatcher callback and guest slot=-1,
with stable TID checked across all observed dispatches. It publishes identity
to the original flip marker without using slot15 TLS. Two checkpoints require
real dispatcher cache-miss progress at flip30/150, include actual guest block target and
a monotonic timestamp, and fail if that boundary was missed. Main block counters
are observations of dispatcher cache-miss transitions, not exact x86 instructions or CPU work.
The existing72 cache-miss callback is wrapped without enabling diagnostic fast-path\nchanges. Cache hits are unobserved. Wrapper/capture costs must never be presented\nas an uninstrumented baseline.
No new periodic collector, signal handler or arena dump is introduced.

Submit wrapper snapshots exact complete DCB/CCB arrays (<=16 pairs, matching
the existing consumer limit) before dispatch. Null paired CCB arrays explicitly
mean empty lanes; unreadable or partially absent arrays reject. Nonempty command
ranges must be dword aligned. Two immediate range reads must agree; this detects
some races, not all mutations while commands are later consumed. All observed
submit results are retained; no retries are silently dropped.
Pad wrapper saves handle/output address/requested count and all returned 128-byte
states (including timestamps) after real HLE. Explicit error/no returned data
means an empty output, never a fabricated neutral state. Thus real differences
in timestamps or other inputs may cause an honest mismatch.

Limits: 1MiB/range, 32MiB/case, 4096 snapshot files, 8192 ledger events,
4MiB journal. Exclusive output creation; failures poison capture.
At flip150 plus principal checkpoint, with no outstanding wrapped call, the
producer flushes a seal. Runner waits for it before terminating QEMU, then
finalize.py hashes bounded snapshots and freezes capture.json with exact log hash.
Without seal/checkpoints/snapshots the gate rejects; no fallback zeros.

Only after T898 release and a coordinated exclusive bank window:
    python3 tests/t899/integrate.py --window-t898-released --runs 2 --out /home/icasula/e2-t897-equivalence/out/t899/integration-01
This performs one build and two guest passes by default (--runs 2), validates the full
producer->journal->manifest->signature gate, and exercises absent capture and
absent checkpoint rejections on temporary copies, preserving original evidence.
The integration receipt always retains equivalence_valid=false; compare status is\nreported separately and never promoted to a valid CPU baseline.
No A/A, CPU gain, portable cache, resource coverage or physical validation is claimed.

Offline checks (no compiler/QEMU):
    python3 -m unittest discover -s tests/t899 -p test_finalize.py -v
    python3 -m unittest discover -s tests/t886 -p test_equivalence.py -v

For future repeated A/A after integration review:
    python3 tests/t886/run72.py --build BUILD/build.json --out NEW_CASES --runs 2
Use same exact72/corpus/flags/input policy in both, preserve all rejections,
preflight conflicts, raw /proc main-TID stats/starttime and boundary latency.
Hashes run offline after the process is stopped. Capture costs remain present
during the pass. Referenced resources remain excluded explicitly by T897;
matching command streams/checkpoints still does not establish full CPU equivalence.

T903 reader correction and mandatory short control:
    python3 tests/t899/control.py --out NEW_CONTROL_DIRECTORY
This reserves the existing bank, checks C: before/after, compiles only a tiny
standalone test, records process_vm_readv ret/errno under installed QEMU and
compares bounded guest+offset copies byte for byte. It covers uint64_t address
arrays, uint32_t size arrays, explicitly null CCB, changed bytes between reads,
overflow/out-of-arena offsets, count/size limits and unreadable mappings.
bounded_read.h rejects any non-readable portion using /proc/self/maps before
memcpy and repeats reads for arrays and payloads. No process_vm_readv in producer.
Mappings can still change concurrently between permission check and memcpy;
the arena-lifetime assumption of the existing consumer applies. A crash cannot
produce a sealed capture. Equal reads do not establish resource stability later.
Only after this control passes may another complete game capture be attempted.
