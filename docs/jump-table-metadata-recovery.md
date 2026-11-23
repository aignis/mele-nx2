# Saved JumpTables recovery in the re-emission adapter

Separate evaluation after4b06d00; historical PC corpus and71566a6 Horizon delivery
remain immutable. No promotion, game NRO or FTP. Branch e1/jump-table-metadata.

The saved ASM is the adapter input, rather than serialized disasm.Function. It
contains verified per-site local-dispatch gates. scripts/relift_driver now retains
these as Function.JumpTables before calling the existing emitter. It validates the
source function/site against an actual decoded indirect JMP, checks that every
target belongs to the saved function's Blocks, preserves target order/duplicates,
and requires NZCV save/restore. Invalid target, site, opcode, flags and duplicate
gate metadata are negative tests. This change does not rediscover CFG edges,
change the disassembler/lifter, raise512, or add arbitrary runtime function aliases.

The independent Python inventory records8298 existing gates across395 chunks.
The Go driver's relift.json records the same function/site/ordered target list for
each chunk and each on/off emission; regeneration requires exact inventory equality.
The70 chunks and module with no such gate retain their reviewed ABI-v2 objects.
For re-emitted chunks, byte-identical ASM retains the reviewed object; changes are
lowered with the existing FlagM2 guard and freshly assembled. Object origins and
both old/new hashes are recorded, not inferred from timestamps.

Function0xfb10 has705 blocks. Its0xfe52 gate has14 saved destinations, including
0xffad. Earlier adapter metadata loss skipped the local gate because705>512 and
sent the intra-function target into a runtime function-only table. The repaired
adapter feeds existing emitter behavior without changing fallback512.

## Regression scope

Go tests include metadata conservation above512, five rejecting controls and real
code_001 re-emission on/off requiring the14 targets. go vet driver passes. All399
reviewed package/dependency/other-command files match baseline hashes; the driver
is the intentional exception plus new metadata recovery/tests. No production
lifter or runtime semantic source is changed.

scripts/check_jump_table_execution.py extracts the actual emitted gate at0xfe52
from each variant, executes its unmodified instructions under QEMU and substitutes
observation-only target bodies. Each variant checks14 destinations plus three
rejected targets for all16 NZCV words:272 checks, zero mismatches. The host-frame
entry/exit is retained; CF is normalized as required by the existing local-branch
contract. The previous emitted gate is executed as a missing-metadata negative:
224 mismatches, precisely14 local targets times16 states. This is a dispatch/frame/
NZCV regression, not a native oracle for the entire formatting function, x87,
MMX, PF/AF/DF, arbitrary callbacks or game startup.

## Reproduction

Evidence root: out/jump-table-recovery. Copy the frozen PC evaluation lifter to a
NEW isolated stage; copy scripts/relift_driver/*.go into its cmd/me1-cpu-check.
Do not overwrite the frozen stage. Build/test inside the copied Go module:
```
go build -o ../relift.exe ./cmd/me1-cpu-check
# Set ME1_JT_SOURCE to original code_001.s and ME1_JT_IMAGE to guest_image.bin.
go test -v ./cmd/me1-cpu-check
go vet ./cmd/me1-cpu-check
```
From out/wt-job-memory (PowerShell, NEW stage paths for repetition):
```
python scripts/inventory_saved_jump_tables.py ../wt-yield/out/lift --out ../NEW-inventory.json
python -u scripts/regenerate_jump_tables.py --stage ../NEW-stage --baseline ../pfof-pc-evaluation --sources ../wt-yield/out/lift --inventory ../NEW-inventory.json
python scripts/check_jump_table_execution.py --stage ../NEW-stage --baseline ../pfof-pc-evaluation
```
The original inventory command used the same parser over code_*.s; the tracked
inventory also includes guest_modules_synth.s (no gates). Compilation worker exact
commands, emitter/compiler hashes and source/object identities are in regeneration.json.
Earlier execution-harness packaging attempts are preserved as jump-execution,
-v2 and-v3 (path conversion, observer immediate encoding, off emission not yet
available); only jump-execution-final is the completed three-variant regression.

WSL guarded link and45-second-per-mode CRT watchdog (SIGINT then5-second kill):
```
cd /mnt/v/masseffect/me1-sw2/out/wt-job-memory
python3 -u scripts/link_jump_table_corpus.py --stage ../jump-table-recovery --baseline ../pfof-pc-evaluation --diagnostics ../crt-bounded-traced-v2 --image ../wt-yield/out/lift/guest_image.bin --mode on
python3 -u scripts/link_jump_table_corpus.py --stage ../jump-table-recovery --baseline ../pfof-pc-evaluation --diagnostics ../crt-bounded-traced-v2 --image ../wt-yield/out/lift/guest_image.bin --mode off
```
Each runtime set retains reviewed objects except the existing diagnostic-only
history/trace dispatcher from4b06d00. Explicit cpu_abi/link_guard covers full links.
ME1_ENTRY=0x80, HLE_LIMIT=2000000, STOP_AT_PLACEHOLDER=1, SAMPLE_MS=500. Runtime HLE
semantics are unchanged. Any placeholder still terminates; no call is bypassed.

## Pending scope

This is local PC implementation/evaluation. Independent review and any unified
runtime/corpus NRO remain pending. Horizon runtime_thread package71566a6 is intact
with279 hashes reverified; its review is independent of this corpus correction.
Native full-function/startup oracle, representative game/menu and console remain
unverified. Final CRT endpoint and regenerated-object counts are recorded below.

## Verified results and next stopping point

Completed emission790 chunk/mode pairs, recovering8298 metadata records per mode.
237 objects per mode are newly compiled;229 per mode retain their old hashes.
Each full set has466 ABI-v2 corpus objects. Function/instruction/liveness/unsupported/
wrapper counts match the corresponding prior reports across all790 pairs.
Both actual guarded ELF links PASS with508 LOAD files and382 archive members.

Both default-quota CRT runs preserve the complete26235-HLE name prefix of the
previous failure and then log40000 HLE names, with no0xffad unmapped stop.
They end via45-second watchdog, exit124, main in function0x73ffe0 and18 RUNNABLE
workers. Last actual HLE is scePthreadMutexUnlock. This is a distinct scheduler
progress dependency: the trace explicitly reports LIFT_YIELD_QUOTA0. No runtime
scheduler default is changed in this cut.

Control with existing ME1_YIELD_QUOTA=1000: on reaches diagnostic HLE limit2000001
(last memcpy) in22.8 seconds, disproving a permanent stop at the preceding loop
under that configuration. Extended on/off tests use HLE limit20000000 and90-second
watchdog. Both reach repeated CPU videoout SubmitFlip:577 and347 records respectively,
then stop through watchdog124. These counts are not equal-time performance evidence,
frame images, visual equivalence, a working menu, or a normal guest return.
No further logical failure or normal completion was observed within this bound.
The first40000 HLE names are logged; later names are capped. Final actual HLE is
memcpy for on and memset for off, recorded by the stop-time thread dump. On stops
on main; off stops in worker12. Samples are symbolized in extended-summary.json
and extended-{on,off}/last-lifted-symbol.txt. A sampled guest block precedes the
watchdog; there is no continuously maintained architectural guest RIP register.

Extended command (WSL; same guarded ELF, no relink or HLE replacement):
```
python3 scripts/run_jump_table_crt.py --elf ../jump-table-recovery/corpus-evaluation/on/link-ordered/lift-host --image ../wt-yield/out/lift/guest_image.bin --out ../NEW-extended-on --quota 1000 --seconds 90 --hle-limit 20000000
# Replace on with off for the companion ELF/output.
```
Advance gate met: both exceed26235 actual HLE crossings, preserve the old prefix,
and execute beyond the corrected0xfe52?0xffad path. Next work is review of the
combined CPU/runtime candidate and representative rendered execution; separately
validate the required cooperative quota policy in the intended game runtime.
Do not label watchdog completion as CRT completion or the SubmitFlip calls as
rendered frames. Exact exit/env/commands, last HLE, sampled locations and binary
hashes are in crt-results.json, advance-proof.json and extended-summary.json.

Delivery71566a6 remains byte-identical across279 sealed artifacts. The historical
PC review manifest remains211bfbd48b7f1acff70e2b06e87bfda9efe52ea4083ddb638cf6c930c9b9f20f.
The new review-manifest.json seals this separate experiment and source snapshots.
