# T22: experimental Switch two-core guest delta

Base: 038a965a on validated 09 / 4d323e05. Branch e1/t22-switch-two-core.
No renderer or 10/10b GC changes. No NRO build, deployment or console promotion.

## Implementation and provenance

Ports the actual runtime/test deltas from B2 3b940ae0, B3 460b51e1 and B4 dbec514a,
with manual include merges preserving native PM4 locks AND label acquire operations.
The B1 tool and regressions are from 8f8199b7, including earlier base-RBP/CFG/numeric
branch repairs. No replacement of the 09 lifter, ABI2, audio or renderer is imported.

B1 is applied to all 466 sealed annotated corpus sources. The outputs match the
previous final B1 delivery exactly: 581,337 added barriers relative to original,
460 changed source files. The index-only delta versus 790422fb / the CFG-fixed
baseline is 134 barriers in 12 objects. Reassembled and checked: 996,819 original
instructions, 75,024 local branch targets and text relocations remain equivalent.
All 466 final Switch objects pass ISA/TLS audit; no forbidden instructions or
MRS TPIDR_EL0. corpus.json pins the exact final objects accepted by the link guard.

The independent CFG audit scans 75,320 functions and 624,229 RBP memory comment
sites. No remaining unordered base-RBP access is reported. Its 65 unordered plain
stores, across 38 comments in 12 files, are separately proven to be flags writes
through the immediately returned TLS context pointer, not guest memory. The proof
checks every exact straight-line suffix from _recomp_guest_context_v2 to the byte
stores at context offsets 0x9c/0x9d. Replacing one pointer with x28 is rejected.
This closes those 65 concrete exclusions for this frozen corpus; it does not
claim coverage of arbitrary future assembly forms or weak-order hardware testing.

ME1_NATIVE_2CORE=1 enables native guest owners plus LIFT_SYNC_CHECKS for all runtime
consumers. ME1_NATIVE_1CORE remains available; enabling both is rejected. The default
is cooperative. Two lowest permitted bits are selected from the effective process
InfoType_CoreMask; fewer than two, failed queries and unsupported high bits abort.
Main retains the lowest-bit 09 role; created owners rotate over the two selected
bits, pinned individually. CP/pending/audio keep the 09 service-role policy and
can share the second bit; no extra physical core rights are assumed.

Every Switch owner verifies svcGetThreadCoreMask and current CPU before guest entry.
LIFT_NATIVE_POLICY records effective rights; LIFT_NATIVE_LAUNCH records requests and
errors; LIFT_NATIVE_AFFINITY records slot/generation, OS TID, requested/applied masks,
ideal/current CPU and query results. LIFT_NATIVE_PROGRESS counts real HLE entries
and slow spin probes per TLS owner/generation (first, powers of two >=1024, final).
Those events witness activity, not guest blocks, time spent executing, or FPS.
Each OS stack is still 4 MiB, at most 48 guest slots: console memory cost is pending.

B4 serializes mutable HLE domains and checks ownership by OS TID, never guest slot.
The first combined boot exposed an integration regression: sceUserServiceInitialize
held misc_service rank 50 before entering io_lock rank 4. An abort breakpoint on the
same ELF produced a stack and x19 points to sceUserServiceInitialize. The correction
is one conditional classification change: only the generated IO-routed families
(localeconv, pad, user service, AudioOut, IME) bypass misc_service; the real IO domain
owns them. The bare fallback and unknown handlers retain exclusion. The macro is
inserted by the real IO sed rule before service_lock, preserving BOM handling.
AArch64 builds/runs with old classification abort on the rank inversion; the fixed
classification reaches the real UserService/Pad/AudioOut HLE with correct results.

## Verification

Component commands/results and source-linked logs are in component-evidence.tar.gz:
B1 unit/regression/numeric branch controls, B1 SDK MP litmus assembly contract,
B2 actual ARM cache macros (two writers/readers), B3 aligned/split/mixed-width labels,
B4 host+ASan/UBSan and AArch64 exclusion/owner/once/callback/PM4/rollback controls,
native guest entry/progress, primitive waits and semaphores, domain locks and HLE
reentry. Negative controls fail as required. SDK owner checks OFF/ON and the final
two-core thread TU pass soft-TLS/ISA checks. Actual Makefile flags and conflicting
options are checked, as are effective sparse masks and failed/mismatched readbacks.

Full-game two-CPU control PASS: IME opens at 516.432 s; completion / first flip
with IME_NAME endstatus=0 at 520.944 s. Controller exits 124, 31 native launches,
17 periodic Cross presses, zero watched errors and zero concurrent QEMU. Every
launched owner plus main has a nonzero event witness, separated by slot/generation.
The corrected run changes only IO service classification relative to the aborted
run, retaining the repaired corpus and all other objects. The final Switch-only
launch diagnostic leaves the tested host thread object identical after stripping
debug, as independently recompiled and compared.

ELF SHA-256: 4eb845b0a5559b46a7720577ce245ce33b98d50fe62fac2afcd18f5d2e29ca0d.
Image SHA-256: f0ebd7260812d4a0e9eab4b81b6c76ba2743bd320ee1803ff2f3b7f90aa6563a.
The game run uses real guest CPU code, a synchronous VC mock and paced silent audio;
this is a runtime gate, not a graphics, sound or menu FPS result. Full command,
initial failure, corrected log and hashes are retained in game-evidence.tar.gz.

## Reproduction and handoff to E2

Worktree /home/icasula/e1-t22-switch-two-core. Evidence bank
/home/icasula/e1-t22-two-core-evidence; game bank /home/icasula/e1-t22-two-core-game.
Use fresh build directories. Do not reuse objects built with a different setting
of LIFT_SYNC_CHECKS: the diagnostic LiftMutex layout differs and all consumers must
be rebuilt coherently. The Switch corpus response is
/home/icasula/e1-t22-two-core-evidence/switch-corpus.rsp, pointing to b1/objects.
Pass it as SWITCH_CORPUS_RSP together with ME1_NATIVE_2CORE=1. The real ELF prerequisite
calls scripts/t22_check_two_core_corpus.py; the original 09 and QEMU timer variant
are rejected. The QEMU corpus differs only by the two required CNTPCT->CNTVCT
opcodes in code_006. The Switch corpus retains CNTPCT and passes the full ISA audit.

Recreate B1 with tools/rewrite_rbp_tso.py against the sealed inventory, then use
B1_BASELINE=/home/icasula/e1-b1-review425-final3-20261124 tests/b1_review425.py to
assemble/compare. Source and object hashes are pinned here. The final archives and
full raw reports remain in the ext4 evidence bank; game image is unchanged from T22.

For console integration E2 must still audit the exact composed ELF/NRO ABI/TLS/ISA,
collect effective role masks and memory cost, and run the B1/B2/B3 hardware litmus
and the shortest relevant menu workload. QEMU max on x86 does not establish weak
ARM ordering. The synchronous VC mock does not test NVK/Horizon or guest writes
concurrent with real GPU readback/DMA; no GPU ownership or menu FPS claim is made.
The concrete GPU ownership access still requiring a real-backend regression is
renderer/switch_videocore/include/core/memory.h, MemoryManager::TryWriteBacking:
its memcpy to GuestToHost(a,size) does not acquire a guest-writer lease. A second
native owner can execute the repaired code_018 guest store 0x110912 while the HLE
owner is in a renderer call; B4 excludes HLE services, not ordinary translated
stores. The missing test must overlap that store with an actual queued readback
and verify the agreed final-byte ownership after completion. The VC mock cannot
run that test. No actual race in NVK is asserted from this inspection alone.
Hardware MP/real readback ownership and console measurements remain explicit gates,
not inferred from this CPU/runtime IME control.
