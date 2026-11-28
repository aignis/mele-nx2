T897: offline integration and A/A protocol

Integration base: T886 7ffe0262; imported 20a7b72f + 95492f07 unchanged
(cherry-picks 13cf27ed + 50932d66). Runtime and E1 HOST_SAMPLE collector are not modified. The bank-only observe.c\nflip marker publishes main_tid/main_calls/main_hash from slot=-1 callers instead of\nmislabeling the slot15 emitter TLS. The runner checks published identity against\nT84_ROLE and /proc boundaries; asynchronous counters remain diagnostics only.\nThis C change is source-only, not compiled while T894 is pending.
No compilation or QEMU is authorized by this protocol while T894 is unresolved.

Offline checks:
    python3 -m unittest discover -s tests/t886 -p test_equivalence.py -v
    python3 tests/t886/equivalence.py CASE_A CASE_B

Acquisition contract for the owner of the existing collector (not implemented here):
each case supplies qemu.log plus capture.json and bounded immutable snapshots.
capture.json schema is t897-capture-v1, log_sha256 binds the original log, complete
must be true only after every submit/input/flip is recorded through flip150.
input_calls_observed counts all input calls including unchanged/zero-button output.
events is one ordered logical-effect ledger with consecutive seq numbers.
No sorting by function name or hash. Every successful work submit is retained.
Retry attempts which caused no new logical work stay in diagnostics with results,
attempt indices and provenance; never silently discard an attempt with effects.
Collector completeness and the classification of attempts require independent review.

submit event: seq, kind=submit, id (consecutive), name, result, buffers.
buffers is [DCB0,CCB0,DCB1,CCB1,...] in API index order, including empty CCBs.
Each snapshot row contains lane, relative path, size bytes, sha256, stable=true.
Storage addresses may be retained diagnostically, not hashed. Only bytes of submitted
command ranges are copied, while valid at submit, without dumping the arena.
Limits: 1MiB per snapshot, 32MiB total per case. Exceeding them rejects, never truncates.
Unknown packets, short reads, missing CCBs, instability or omitted events reject.
Referenced resource bytes are not traversed or certified; no full-work equivalence claim.
input event: seq, kind=input, name, result, request and response snapshot rows.
Save complete request and output structs at the call boundary, not only pad mask changes.
flip event: seq, kind=flip, id=1..150, result. Keep return order/results.
diagnostics contains global FAST_HLE, retries and raw attempt records, never compared.
Example manifest construction is executable in test_equivalence.py (synthetic protocol
fixture using a real PM4 stream; no live collection or measured A/A).

Principal evidence is independent from flips:
T84_ROLE tid=... role=guest slot=-1 must uniquely identify the main guest TID.
At each measured boundary, the principal itself must emit:
T886_MAIN_PROGRESS tid=... slot=-1 flip=30 blocks=... checkpoint=...
T886_MAIN_PROGRESS tid=... slot=-1 flip=150 blocks=... checkpoint=...
A marker must read counters owned by that principal, on that principal. Do not read
the flip emitter's TLS; slot15 is not main. Checkpoint is a stable semantic boundary
identity, not a wall timestamp, global counter, retry count or guessed guest RIP.
Blocks must advance within each run; exact block/hash/HLE counts are diagnostics,
not cross-run equality gates. If current collection cannot supply these records,
integration deliberately blocks rather than fabricating them from slot15.
No new collector or modification of E1's collector is included in T897.

After T894 and explicit coordinated window: verify exact72 ELF/corpus/runtime,
FAST_HLE=1, same input/dump/seed101/affinity0,1, no sampler/debugger, and no builders.
Use existing run72.py for two 150-flip runs, warmup30. Preserve preflight/exclusivity,
raw main-TID /proc/stat and starttime at both boundaries, inputs, captures and failures.
Collector must finish all capture writes/manifest before the runner final comparison;
if that handshake is unavailable, compare separately offline after sealing.
Capture costs may perturb timing; record equal instrumentation and do not label
this instrumented A/A as an unperturbed CPU reference.
run72.py now fails closed without capture.json and never declares VALID_BASELINE
from FAST_HLE equality, function-name sequences, or zero TLS hashes.
Matching versioned per-submit signatures, input bytes, event order/results and
principal semantic checkpoints yields MATCHED_OBSERVED_SCOPE only. Referenced
resources and complete principal CPU workload remain explicitly uncertified.
T886 historical runs remain preserved and invalid as an accepted CPU baseline.
