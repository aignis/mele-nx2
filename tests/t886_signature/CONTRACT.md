# T886 integration contract for E2

`tools/submit_signature.py` is a standalone Python offline module. It imports the
existing `tools/pm4_dump.py` opcode dictionary and follows its PM4 header and
inline draw/dispatch/register decoders. No runtime hooks or timing are installed.
Run: `python3 -m unittest discover -s tests/t886_signature -v`.

Call `signature(submits)` with submits in API arrival order. Each submit contains
buffers in the original array order, with `lane` DCB or CCB, `size` in bytes and
`data` an immutable exact byte snapshot. Include empty CCBs and preserve submit
boundaries. `address` may accompany a buffer for diagnostics but is not hashed.
Snapshot acquisition must happen at submission while memory is valid; a short,
unreadable or unstable read invalidates the sample. Do not use address-only
telemetry, silently substitute empty bytes, or recover by skipping a submit.
The module does not perform reads or establish that snapshots were race-free.

Rules are exported as `RULES`; the schema is versioned. Only external buffer
storage addresses are omitted: the runtime consumes the byte sequence of the
submitted range; relocating identical storage does not change that sequence.
All embedded addresses, register words, flags, NOP marker payloads, padding,
packet sizes and order remain significant. There is no timestamp normalization,
resource remapping, tolerance, region exclusion or hash-specific rule.

Supported: type-2 words; type-3 NOP, CLEAR_STATE, CONTEXT_CONTROL,
INDEX_TYPE, NUM_INSTANCES, inline SET_CONFIG/CONTEXT/SH/UCONFIG_REG,
DRAW_INDEX_AUTO, DRAW_INDEX_OFFSET_2 and DISPATCH_DIRECT. Lengths are checked.
The work list describes encoded work, including initiators; it does not claim
execution of predicated commands, actual instance counts or GPU completion.
Register payloads are retained exactly, not interpreted as resource contents.

Other operations reject the entire signature, including indirect buffers,
indirect draws/dispatches, indexed draws with explicit external index bases,
DMA, waits/events and constant-RAM operations. Do not compare rejected samples
as equal. Extend coverage with a reviewed decoder and tests before using them.
The existing full capture rejects at ACQUIRE_MEM: this delivery is not yet a
complete equivalence gate for real T886 submits. The fixture is an ordered
subset of 360 original supported packets (19 encoded work commands), with
source SHA256 and original offsets in fixture.json; it is not replayable.

A matching digest is a strict command-content invariant under SHA256 collision
assumptions. It does not certify referenced shader/index/vertex/texture memory,
preexisting GPU state, CCB/DCB interleaving, scheduling, final pixels, or CPU main
thread workload. Different digests indicate different content, not necessarily
different rendered work. Main-thread cost, HLE work and thread identity still
need independent profiling; this module proves no CPU speedup or 20% threshold.
Integrate observations only after that profile as requested, and keep signature
processing outside the timed region. Compare version, validity, submit counts,
work list and digest; retain rejection location and raw snapshot provenance.
