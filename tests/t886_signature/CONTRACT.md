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
DRAW_INDEX_AUTO, DRAW_INDEX_OFFSET_2, DRAW_INDEX_2, DISPATCH_DIRECT,
ACQUIRE_MEM, WAIT_REG_MEM, EVENT_WRITE (one-word no-address form, indices
0/4/7 only), EVENT_WRITE_EOP, EVENT_WRITE_EOS and DMA_DATA.
All headers, lengths and payloads participate in the hash, including synchronization
controls, polling intervals, fence values, address words and DMA sizes.
The work list describes encoded work, including initiators; it does not claim
execution of predicated commands, actual instance counts or GPU completion.
Register payloads are retained exactly, not interpreted as resource contents.
Fixed payload lengths are checked; unknown packet types/opcodes, truncated ranges,
unreadable snapshots and unsupported EVENT_WRITE forms reject the whole sample.
This is framing/layout validation, not a GPU legality validator for every bitfield.

T892 inventory: corpus.json records all 12 available *.pm4 files recursively in
out/gnm, SHA256, byte lengths, every opcode/length pair and counts. No prefixes
were selected. The complete 92,584-byte corpus (4,603 packets) is included under
corpus/ for reproducible tests. The earlier inline-only fixture remains preserved.
Pending opcodes found in that corpus were 27/3c/46/47/48/50/58 (hex); all are
now supported for the observed formats. No CCB-labelled capture was available;
CCB framing and lane identity are tested with the same decoder and empty lanes.

Lengths and field layouts reuse the existing shadPS4 definitions:
PM4CmdDrawIndex2=5 payload dwords, PM4CmdWaitRegMem=6,
PM4CmdEventWrite=no-address 1, PM4CmdEventWriteEop=5,
PM4CmdEventWriteEos=4, PM4DmaData=6, PM4CmdAcquireMem=6.
corpus.json records the source pm4_cmds.h path and SHA256 used for this contrast;
tools/pm4_dump.py remains the opcode-name and inline decoder reference.
No upstream file is edited or required at execution time.

Indirect buffers, indirect draws/dispatches, WRITE_DATA, constant-RAM operations
and other unobserved formats remain unsupported and reject the entire sample.
There is no recursive guest-memory reader. Explicit addresses in indexed draws,
DMA, waits and events are retained, but the referenced resource data is neither
read nor certified. Register values may reference resources that changed while
commands stayed identical. Matching full command streams therefore does not
establish matching shaders, indices, textures or other external inputs.

A matching digest is a strict command-content invariant under SHA256 collision
assumptions. It does not certify referenced shader/index/vertex/texture memory,
preexisting GPU state, CCB/DCB interleaving, scheduling, final pixels, or CPU main
thread workload. Different digests indicate different content, not necessarily
different rendered work. Main-thread cost, HLE work and thread identity still
need independent profiling; this module proves no CPU speedup or 20% threshold.
Integrate observations only after that profile as requested, and keep signature
processing outside the timed region. Compare version, validity, submit counts,
work list and digest; retain rejection location and raw snapshot provenance.
