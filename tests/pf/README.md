PF differential fixtures for NRO74 (tests only)

From WSL/ext4, with gcc, aarch64-linux-gnu-gcc and qemu-aarch64-static:

    python3 tests/pf/run.py --out /home/icasula/t799-baseline

This generates 39 standalone .S fixtures and runs 2048 samples per fixture
with both incoming PF values, boundary/count cases and deterministic random
operands. Baseline self-check never accepts a candidate. The PF/AF writer is
extracted verbatim from B1 code_000.s; an original ADD RBX,8 block is included.
Use --corpus /absolute/path/to/sources to select another ORIGINAL corpus.
The input is read only; generated files, executables and logs stay in --out.
B1 objects, response file and sources are never rewritten.

Apply E1's external pass to copies of the generated .S fixtures, preserving
filenames, then run:

    python3 tests/pf/run.py --out /home/icasula/t799-diff --candidate /absolute/path/to/rewritten-fixtures

Missing fixtures, assembly errors, QEMU failures and unequal observations fail.
results.json and per-case original/candidate logs retain evidence; manifest.json
records the original source hash. No pass is implemented or invoked here.

The harness links runtime/bare/guest_context.S unchanged. This is the real TLS
lookup, not a replacement context stub. PF/AF bytes 0x9c/0x9d, NZCV and explicit
live consumers x23-x25 are compared. Separate consumers keep x3/x4/x5/x6/x16
live across the PF template; pointer values are compared within identical
static Linux layouts. This does not prove complete runtime ABI preservation.
Call observer and unknown indirect branch are test boundaries, not real HLE.
Readers are explicit context consumers; synthetic SETP/CMOVP/JP patterns are
not claimed to be original translator output. Conditional writes and shifts
model preservation edges, including masked-zero counts. They do not certify
x86 instruction translation semantics. Only the original ADD block is a
whole original instruction block; this is not a full-game corpus replay.

native.c executes real x86 ADD+SETP+PUSHFQ+LAHF without masking PF and checks
all three readers agree. QEMU's production ADD PF byte must match all 2048
native samples. Existing tools/difftest/compare.py masks PF in LAHF/PUSHFQ;
those masked checks are not used as an oracle. Suppressing the production PF
store is a mandatory detected negative. Additional AF-store, live-w4 and
NZCV mutations must also be detected. No candidate implementation is
accepted by the baseline run.

T786 contract (provided by the orchestrator from the investigator's report):
PF is context+0x9c, AF context+0x9d must remain unchanged. Recognize exact
PF/helper/store templates only. Unknown variants remain intact. CFG liveness
is conservative: calls, unknown exits, PF readers and unmodelled opcodes keep
PF live. Conditional writers do not kill PF. Remove only with PF and w4/x6/x16
dead and after proving helper effects. The helper source has TLS loads and
x16 writes, no stores/calls/NZCV/FP/SIMD effects; Linux execution here links
that source. This is not physical Switch validation of its TLS environment.

Additional fixtures cover TEST;TEST;JP, CMP;IMUL;JP, ADC/SBB, DEC, a successor
reader, unknown opcode/template, HLE boundary and LAHF/SAHF/PUSHF/POPF
contracts. These last contracts explicitly materialize PF; actual lifter
LAHF/PUSHF output still requires separate verification, since existing
difftest coverage is incomplete. The synthetic IMUL leaves PF unmodified
because PF is architecturally undefined there: a conservative pass must
preserve the incoming writer rather than use that instruction as a kill.

Each candidate writes a *-deletions.json audit. Added/replaced lines, deleted
AF stores and changes in protected unknown/call fixtures fail. This is a
coarse audit, not proof that each deleted template met CFG/register liveness.
Pass --second-pass /absolute/path/to/twice-rewritten-fixtures to require exact
idempotence per fixture. That directory must come from running E1's pass a
second time, independently; the test suite never implements the pass.

Even a successful fixture differential is NOT acceptance of E1's pass:
candidate_accepted is always false. Full-corpus exact deletion auditing,
unknown-template preservation, target helper equivalence and real-reader
coverage remain E1 acceptance requirements. Baseline runs merely validate
the bank. The comparison observes final PF conservatively even at exits.

The checked-in baseline.json is a harness self-check using unchanged fixture
inputs for both candidate and second-pass arguments. It validates the command
path only; it does not demonstrate idempotence of a real optimization pass.
