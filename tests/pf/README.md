PF differential fixtures for NRO74 (tests only)

From WSL/ext4, with gcc, aarch64-linux-gnu-gcc and qemu-aarch64-static:

    python3 tests/pf/run.py --out /home/icasula/t799-baseline

This generates 26 standalone .S fixtures and runs 2048 samples per fixture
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
store is a mandatory detected negative. No candidate implementation is
accepted by the baseline run.

T786's exact specification was not available in the inspected local trees.
These fixtures implement the explicit task requirements; comparison against
that specification and E1's real rewritten fixtures remains pending.
