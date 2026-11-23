# Executed SkipFlags evaluation gate

The emitter/disassembler packages are copied byte for byte from the frozen v2
`out/pfof-review-v2/lifter-final-source`. Only the saved-CFG driver changes:
`--no-liveness` disables its existing pass; reports count and list each SkipFlags
site by chunk/function/block/address/opcode. No new flag-liveness analysis.

`out/pfof-pc-evaluation/skipflags` executes eleven blocks with two consecutive
producers (ADD/SUB/XOR/AND/OR/CMP/TEST/NEG/SHL/SHR/SAR followed by live ADD), then
SETP/SETO/JP/JE/JO. Inputs cover16x16 boundary/parity values. Native Windows x86
runs the original bytes; QEMU executes emitted ARM through real call_guest_cb
and real host v2 context. Each variant has2816 records, comparing all32 bytes of
input/output storage, including the first producer result when used by ADD.
Liveness on and off both match native exactly and match each other. Eleven
first-producer flag computations are actually omitted: their emitted instruction
segments differ, not only SkipFlags metadata. Arithmetic effects remain.

Executable negatives: dropping actual PF stores yields1419 mismatching records;
inverting emitted b.eq branches (JP/JE consumers) yields2816. Both run and finish; the comparator
rejects their results. Reports retain binaries, raw records, sources and commands.
This is a focused execution gate, not a whole-corpus or Horizon result.

```powershell
# Existing frozen copy plus instrumented driver, built from its module:
go build -o ../relift.exe ./cmd/me1-cpu-check
# From this worktree; choose a new output:
python scripts/check_skipflags_execution.py --lifter ../pfof-pc-evaluation/lifter --out ../NEW-skipflags
```

The driver records SkipFlags sites, not removed guest instructions. Subsequent
corpus gates must report actual omissions per chunk, guard ABI-labelled real
objects, compare on/off regressions, and preserve failed cases without promotion.
