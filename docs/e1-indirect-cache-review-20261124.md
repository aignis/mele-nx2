# Independent CPU indirect-cache review

Verdict:ACCEPTED for the current cooperative base only. Reviewed
2afc539b9aceba0d7d2cc82ff0ac9ccbf1e02aa1 on81575e60. No rebase,integration,
implementation edits or long benchmark in this review. The verdict does not
approve this code for Step3a/3b TLS/native guest execution.

## Resolution,entry state and collisions

runtime/bare/dispatch_guest.S allocates4096 aligned16-byte entries. The hash is
(rip XOR(rip>>12))&4095;the entry stores the full64-bit RIP and target pointer.
A hit requires equal full RIP and nonzero pointer;BSS zero pairs cannot turn
RIP0 into a valid hit. Different RIPs with the same index force a new lookup
and replace the old entry. Null resolutions are never inserted,so repeated
unresolved targets continue through the existing guest-external/host fallback.

The cache consumes only mappings returned by recomp_lookup_guest from the
sealed dispatch table. scripts/patch_dispatch_counter.py changes exactly its
counter fragment to atomic add/load,not entries or binary-search semantics.
Independently applied it to the accepted generated table:exact intended delta,
idempotent second application,and unknown input rejected. The generator now
emits the same counter fragment. No stale negative-cache entries or dynamic
resolver lifecycle is introduced.

## Quota,diagnostics and architectural state

Fast hits load the shared cooperative lift_quota_left. Values0/1 take the
original slow path without committing a decrement;values>1 decrement once.
Thus the original quota reload/yield,HLE-depth,runnable-owner and disabled-
quota behavior remains at the original slow boundary. The hit path itself
does not yield between load/store. It uses only flag-neutral integer/branch
instructions,restoresx1/x2/x3/x17,and keepsx16 as the documented dispatch
target scratch. Call hits tail-branch with the incoming LR;the target returns
directly to the same caller. SIMD,FPCR/FPSR and NZCV are untouched by hits.
Existing slow frame/lookup/external branches remain unchanged apart from
cache publication and atomic lookup accounting.

Active lift_fast_diag_block or recomp_sample_enabled bypasses hits;builds
with LIFT_SHEPARD_TRACE/LIFT_INDIRECT_DIAGNOSTIC omit the fast path. Host
T1_PROGRESS adds that diagnostic define. Switch initialization copies the
current diagnostic enable state into the existing fast gate. Lookup counts
measure actual slow lookups when sampling is disabled,not all guest branches;
optional hit accounting remains separate.

## Concurrency and future TLS boundary

Current guest fibers execute on one OS owner,with no scheduler call in cache
load/publish sequences. The diagnostic/UI threads do not execute these guest
cache entrypoints. Atomic counters do not by themselves certify the rest of
the cache for multiple native guest owners. Shared16-byte pair publication
relies on the documented alignment/Normal-memory/LSE2 assumptions;there is
no real contended-thread contract here. Do not expand this acceptance to native
threads merely because individual assembler instructions compile.

CACHE_FAST uses ADRP/ADD directly on global lift_quota_left. Step3a changes
that symbol to TLS,so it requires the accepted soft-TLS addressing contract
and preemptive quota semantics before any rebase. It must never silently
replace per-thread quota with a shared global. Future native testing must
cover collisions/replacement under contention,per-owner quota,diagnostic
transitions,and complete guest state. Step3b stays isolated.

## Checks and limits

- Existing run_cache.sh rebuilt/reran from a git-archive snapshot of2afc539b:
  counters OFF/ON both PASS;quota100 including0/1 boundaries,call/jump hits,
  colliding RIPs with distinct targets,diagnostic/sample bypass,GPR/SIMD/
  NZCV/FPCR/FPSR hit snapshots. No new production test code was written.
- Existing run.py/run_shim.py/run_memory.py reran via Windows system-QEMU:
  all runners PASS,including expected historical negative cases. Memory test
  confirms the expected distinction between Normal and Device mappings.
- devkitA64 compiled production cache ASM counters OFF/ON with
  cortex-a78c+crypto,-mtp=soft,-fPIE;both disassemblies have0 prohibited
  instructions/system-register references including MRS TPIDR_EL0.
- No long benchmark. Author's150s A/B does not establish IME completion or
  a stable performance gain. Full game gate remains an integration-stage
  requirement for this CPU/runtime change;it was not requested/rerun here.

Raw:/home/icasula/e1-indirect-review-20261124 and
V:/masseffect/me1-sw2/out/e1-indirect-review-20261124. Machine evidence:
e1-indirect-cache-review-20261124.json. Linux lacks system-QEMU,so existing
reference runners used the already-installed Windows tools instead.
Persistent GPU-cache B1/B2/B3 remain separately rejected in
e1-pipeline-cache-review-20261124.md;this CPU verdict does not alter them.
