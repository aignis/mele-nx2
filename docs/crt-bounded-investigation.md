# CRT beyond the diagnostic HLE 2001 boundary

Separate cut after runtime-thread Horizon preparation71566a6. No runtime/corpus
promotion, new game NRO or FTP. Frozen cfe8461/ce1c6ad/cc55cb6 remain review units.

The 2001 stop is diagnostic: ME1_HLE_LIMIT=2000 causes host_shim_hit to _exit(41)
before executing invocation2001. Raising only the environment limit on the actual
frozen liveness-on ELF passes that point: limit20000 exits41 at20001/sinf;
limit2000000 exits40 at INDIRECT_UNMAPPED guest RIP0xffad, last HLE memcpy.
Raw original-ELF runs: out/crt-bounded-investigation. They use ME1_SAMPLE_MS=500,
a45-second (35 for20000) wall watchdog with SIGINT then5-second kill fallback.

To retain all nearby HLEs, the second preparation recompiles ONLY lift_dispatch.o
with existing ME1_HLE_HISTORY and LIFT_TRACE_MAX=40000. Code change makes that
existing cap overrideable and dumps existing history on limit/unmapped termination.
Defaults and HLE behavior remain unchanged. Explicit CPU ABI/link_guard validates
508 LOAD files and382 archive members per actual on/off diagnostic ELF. The other
runtime objects and all466 corpus objects per mode are reused from the reviewed
PC evaluation. They are not rewritten or relifted. No HLE return is substituted.
Raw logs, exact env/commands, runtime source, maps, policies and guarded manifests
are under out/crt-bounded-traced-v2. The first traced preparation's failure remains
in out/crt-bounded-traced (results commands had resumed-control objcopy first,
not the original linker; final builder uses linked-manifest.command). The replayed
objcopy only re-stripped the historical negative copy; its sealed hash is verified
unchanged alongside both frozen ELFs and context/dispatcher objects.

Exact controlled reproduction (WSL):
```
cd /mnt/v/masseffect/me1-sw2/out/wt-job-memory
python3 scripts/investigate_crt_bounded.py --stage ../pfof-pc-evaluation --out ../NEW-crt-traced --image ../wt-yield/out/lift/guest_image.bin
```
Each mode runs limits2000,20000,2000000, ME1_ENTRY=0x80,
ME1_STOP_AT_PLACEHOLDER=1 and ME1_SAMPLE_MS=500. Each run has a45-second watchdog,
SIGINT (existing thread dump), then kill after5 seconds. Exit41 is a configured
limit; exit40 is a concrete placeholder stop. Neither is startup completion.

All six diagnostic runs completed within their watchdog. On/off both execute
26235 HLE calls at the expanded limit, ending at guest RIP0xffad after memcpy
(import site0x1cf6700). Both smaller limits match counts/endpoints too. This is
endpoint/count agreement, not an oracle for all intermediate semantics.

## Concrete next blocker

At the expanded stop the existing HLE executes real init, creates/runs two fibers
(entry0x2d3e0), then reaches indirect JMP RAX at0xfe52 in function0xfb10. Guest
target0xffad is valid x86 and is ALREADY emitted as L_fn_0xfb10_loc_0xffad in
code_001. Runtime recomp_lookup_guest indexes function entries, so has0xfb10 but
no0xffad row. Publishing an arbitrary local label as a callable function would
also violate the host-frame contract: function prologue pushes LR while the
external jump path pops it. That shortcut is not implemented.

The existing arm64_lifter emitLocalJumpTable uses Function.JumpTables when present;
otherwise it emits the fallback chain only for <=512 blocks. Here there are705.
me1-cpu-check reconstructs Blocks/BlockOrder/EndAddr from historical ASM but does
not reconstruct JumpTables. Historical code_001.s has the0xfe52 local gate and14
specific destinations, including0xffad. The new corpus therefore loses a necessary
per-site local-dispatch gate. diagnosis.json and historical-fe52-local-gate.txt
record targets and source hashes; emitted-fb10.s retains the full failing function.
This is adapter metadata loss, not an unsupported-opcode conclusion or PF/OF fix.
No code-generation change is made in this cut.

Advance criterion for the next correction: recover verified per-site JumpTables
using existing recovery/metadata; execute this real indirect path preserving host
frame and guest NZCV/side flags in on/off modes, retain unmapped-target negatives,
then repeat the bounded CRT and report the next real endpoint. Keep emitter-v2 and
PC evaluation outputs immutable and label any corrected corpus as a separate
experiment pending review. Do not raise the global fallback cap merely to mask
missing metadata; do not bypass calls or add fake HLE success returns.

No native full-CRT oracle, game entry completion, menu, renderer or Horizon claim.
