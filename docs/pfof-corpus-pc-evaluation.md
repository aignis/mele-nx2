# Frozen PF/OF v2 corpus: PC evaluation, not promotion

Branch `e1/pfof-pc-evaluation`. Preceding cuts: `cfe8461` fixes the runtime OS-thread
binding; `ce1c6ad` executes the real SkipFlags gate. The new corpus is isolated in
`V:/masseffect/me1-sw2/out/pfof-pc-evaluation`. Runtime and compatible corpus form
one review unit. No historical candidate, directed NRO or root checkout is replaced.
No game NRO, FTP, Horizon execution, performance or cycle campaign is produced here.

## Frozen emitter and inputs

`full-freeze-verification.json` verifies399 unchanged files across pkg/cmd/vendor
and go.mod/go.sum against the reviewed `pfof-review-v2/lifter-final-source`.
The sole exception is `cmd/me1-cpu-check/main.go`: instrumentation of the existing
SkipFlags pass plus `--no-liveness`, with per-chunk sites/opcode counts. No change
to the v2 lifter, disassembler, decoder, emitter or flag representation.
`instrumented-driver.json` fixes executable, driver source, Go version and commands.
The embedded Go VCS revision2b1a2a0/dirty is inherited containing-workspace metadata,
not PS4Recomp provenance. The actual frozen source hashes are authoritative.
Go test/vet passed for pkg/disasm, pkg/lifter and cmd/me1-cpu-check.

Original image: `out/wt-yield/out/lift/guest_image.bin` (41426944B), original saved
465 chunks and module. All are hashed before/after preparation. The driver decodes
original bytes with existing `disasm.Decode`, preserving saved CFG boundaries.
It does not rediscover all CFG edges or prove the old reachability analysis.
All5713 instructionless shim bodies are classified as flag-neutral wrappers and
preserved, not silently replaced by generated RETs. The decoder/wrapper regressions
from the v2 review remain historical evidence; their code is unchanged.

## Executed SkipFlags gate

See [pfof-skipflags-execution.md](pfof-skipflags-execution.md). Eleven first producers
(ADD/SUB/XOR/AND/OR/CMP/TEST/NEG/SHL/SHR/SAR), then live ADD, then emitted SETP/SETO/
JP/JE/JO. Original x86 bytes execute natively; ARM uses real context and callback.
2816 records per variant,32B input/output each: on/off both match native exactly.
Eleven dead flag computations are genuinely omitted; arithmetic effects remain.
Executed negatives: dropped PF stores1419 mismatches, inverted b.eq JP/JE consumers
2816. Raw records, binaries and exact generated source remain in `skipflags/`.
These are not2816 full-game paths. Original result field `inverted_parity_branches`
was named too narrowly: the saved mutation also inverts JE. Current documentation
and generator annotation clarify this without changing archived results/binaries.

## Corpus counts and actual omissions

Both on/off variants assemble466 new ABI-v2 objects:465 chunks plus module.
There are6584913 decoded x86 instructions and75320 functions total:69607 decoded
functions,512 saved wrappers in chunks,5201 module wrappers. Zero unsupported
helper references in each emitted variant. This is an emission/assembly count,
not a claim that every opcode implementation or function executes correctly.

`corpus-evaluation/results.json` records per-chunk inputs, outputs, compiler
commands, hashes, SkipFlags counts/sites and lowering statistics. On:244949 marked
sites; off:0. `actual-omissions.json` checks every marked instruction segment
against off:244949 actual instruction-count reductions,0 non-reducing sites.
463 chunks change lowered ASM; two zero-SkipFlags chunks and the module are equal.
The omitted work is flag computation, not244949 removed arithmetic operations.

No old positive object is used. Completed objects from this same preparation are
retained across conversion resumptions:172 and221-object checkpoints are unchanged.
Original threaded conversion unnecessarily requested entry statistics for functions
without FlagM2 sites. Final independent workers reuse the same `rewrite` site
liveness and omit unused entry statistics. Three completed chunks, including012,
produce byte-identical lowering under both modes (`conversion-equivalence.json`).
Original drivers and checkpoints are preserved. No safety verdict at a FlagM2
site is relaxed; every compiled object is checked for exact ABI.

## Full guarded links and mixing controls

`corpus-evaluation/{on,off}/link-ordered/linked-manifest.json` both PASS, with explicit
policy ID `ME1CPU2:NZCV_OF:PF_AF_DF_HOST:X87_F64:MMX_SEPARATE:MXCSR_RC_FTZ:CTX832`.
Each binds466 real corpus objects,34 newly rebuilt runtime objects,508 LOAD files
and382 archive members; tools, compiler/linker, order and hashes checked before/
after actual link. RSP includes the module. Context C/ASM and all corpus notes
are verified. Existing link_guard and cpu_abi implementations are unchanged.
The Linux runtime is rebuilt with real Oodle (OODLE=1), no new HLE substitutes.

Three prelink negatives per variant explicitly allow substituted object hashes,
then require rejection by CPU ABI: actual historical v3 code_012.o; runtime context
with ABI note removed; emitted corpus object with ME1CPU1 marker. These project
known LOAD paths to real substituted objects in a negative plan. No mixed binary
is presented as linked or executed. Positive links are not repeated on control
resumption: snapshots/ELF identities are checked, then unfinished negatives run.

The default late-libc GNU link failed CALL26/JUMP26 ranges to IFUNCs (memcpy/memset/
memmove/strlen) after corpus growth. Its log/map remain in `on/link/`. Reusing GNU
archive grouping before the corpus places host libc/libgcc near the initial IPLT;
both actual guarded links pass. No hand-written memory routine, compiler change
or new veneer implementation. A negative adapter initially could not remove the
C ABI section because debug relocations referenced it; strip-debug is applied
only to negative copies. Positive runtime objects are untouched. The failed
preparation log is retained under off/link-ordered/negative-preparation-failed-strip.txt.

Final Linux binaries (static ELF, not NRO):

| Variant | Bytes | SHA-256 |
| --- | ---: | --- |
| on | 300597680 | c3ef5fdc049e551e6294f5af69fdee32e4ac9abcb0bb3bb28cdcdb9067341c63 |
| off | 313841728 | f701a76e46620dce19df6b057cf6e47f8e1034066bcdd9df9170b23bc23607c8 |

Paths: `corpus-evaluation/on/link-ordered/lift-host` and the corresponding off path.
Existing accessor static gate passes on each actual full ELF, with the newly
linked Switch runtime-thread fixture as its Switch reference. Each full ELF has
one named long-range accessor veneer: ADRP/ADD/BR through x16 only. Its saved
disassembly and `full-accessor-veneers.json` check that extra call path too.

## Executed game coverage and limits

- Complete function0xb9c30 from each actually emitted code_012.o:32 native x86/ARM
  differential cases per variant, byte-identical results.25 cases exercise the
  vector body/two VPMULHUW sites. Actual runtime callback/shim objects are used.
  Other45 functions, short-stream memcpy branch, all side effects and concurrency
  are outside this bank; missing dependencies terminate explicitly if reached.
- Full guarded on/off ELF through CRT entry0x80: both stop with exit41 on HLE
  invocation2001 under configured limit2000, last scePthreadMutexUnlock. Only the
  first48 HLE names are logged; those and the endpoint match. This does not compare
  the unlogged middle or establish CRT completion. Repeated mutex/thread-id calls
  at this boundary remain undiagnosed, not evidence of a working menu.
- Existing block entry0xb3ded0: both return RAX0, exit0,19 HLE calls ending wcscmp;
  all19 logged HLE names and summaries match. No native full-block oracle.

The paired smoke logs/results are in `game-entry/`; they are labelled bounded
endpoint agreement, not full-game semantics or visual correctness. There is no
renderer execution or PNG reference in these CPU tests. The static corpus size is
not dynamic instruction/function coverage. LOCK concurrency/alignment, full x87/
MMX/MXCSR semantics, representative startup/menu and Horizon remain pending.

## Runtime-thread correction is a separate exercised path

See [runtime-thread-context-v2.md](runtime-thread-context-v2.md). Production
runtime_thread invokes the real prologue on a new libnx OS thread after scheduler
init in UI main. Binding the existing g_main_cpu fixes22/22 checks in hosrun;
omitting only activation produces6 failures. Actual fiber roundtrip and distinct
OS-thread IDs are checked. Guest bodies are explicit ASM fixtures, not this
full corpus. The Linux full-game entry above runs on its host main OS thread.
Neither test is a Horizon run, and the directed NRO's prior PASS is not used to
claim this handoff was covered there.

## Exact commands and repetition

Start from a new stage copied from the frozen v2 source and instrument only its
cmd/me1-cpu-check/main.go with the tracked driver. The preserved stage already
contains all399 fixed input files and `frozen-source.json`. Build in its module:

```powershell
# cwd: out/pfof-pc-evaluation/lifter
go build -o ../relift.exe ./cmd/me1-cpu-check
go test ./pkg/disasm ./pkg/lifter ./cmd/me1-cpu-check
go vet ./pkg/disasm ./pkg/lifter ./cmd/me1-cpu-check
# cwd: out/wt-job-memory; fresh output/stage for a new attempt
python scripts/check_skipflags_execution.py --lifter ../pfof-pc-evaluation/lifter --out ../NEW-skipflags
python -u scripts/evaluate_pfof_corpus.py --stage ../pfof-pc-evaluation --sources ../wt-yield/out/lift
# --resume verifies/reuses same-stage completed objects; never point at a historical candidate
python scripts/check_corpus_flag_omissions.py ../pfof-pc-evaluation/corpus-evaluation
```

The actual preparation resumed twice; original and current conversion sources,
commands and retained object hashes are archived. Use NEW paths to repeat.
Runtime build was launched from runtime/host in WSL after creating the build dir:

```sh
make -f /mnt/v/masseffect/me1-sw2/out/pfof-pc-evaluation/runtime-only.mk runtime-only -j6 BUILD=/mnt/v/masseffect/me1-sw2/out/pfof-pc-evaluation/runtime-host OODLE=1
cd /mnt/v/masseffect/me1-sw2/out/wt-job-memory
python3 scripts/guard_pfof_pc_link.py --stage ../pfof-pc-evaluation --mode on --historical ../pfof-game-candidate-v3/corpus/code_012.o
python3 scripts/guard_pfof_pc_link.py --stage ../pfof-pc-evaluation --mode off --historical ../pfof-game-candidate-v3/corpus/code_012.o
# --resume-controls checks the existing full positive rather than repeating it
python3 scripts/check_pfof_game_entry.py --stage ../pfof-pc-evaluation --image ../wt-yield/out/lift/guest_image.bin
```

`check_cpu_chunk.py` exact commands and all source/object identities are recorded
by game-function-{on,off}/results.json and the review manifest. Actual linker
commands are in each linked-manifest, including implicit runtime/archive inputs.
Full source snapshots and an artifact ledger accompany the versioned summary
`pfof-corpus-pc-evaluation-results.json`; do not confuse source paths from an old
manifest with the current branch's changed runtime-thread implementation.

## Preservation and review status

Rechecked282 v2 artifacts,222 earlier integration artifacts,465 experimental v3
objects, three historical candidate files and all three REVIEW_BLOCKED markers.
Directed NRO remains SHA2561a91b093e7d9f1442c2b6dd988495dc90de0805b6e89d139f5d7d7c2c56839d2.
Current evaluation is not promoted. Preserve compatible runtime/corpus together
for independent review; do not merge one side separately. No blocker from another
agent was used to stop this cut, and no Horizon or cycle result is inferred.
