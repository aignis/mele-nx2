# Offline discriminator: slot15 and Bink recursive mutex, 24 November 2026

Result: the condition at guest 0x2675e18 belongs to a Bink recursive mutex. Its concrete wake producer is the final-depth release path 0x60b830 -> 0x60b330 (exchange ownership to zero) -> 0x1cf6240 (scePthreadCondBroadcast). The captured samples cannot identify the guest thread that owned it or that thread's next dependency. This is the concrete offline limit, not proof of a missed signal or permanent deadlock. Production remains exactly 28bff63ed6e1e5b77057bddd8a8ac60c2d6ffe83; no new guest runs, compilation, CPU/runtime edits or integration changes.

## Address and predicate reconstruction

All guest addresses below are raw file offsets: lift_guest_arena.c:98-110 copies the existing image to guest+0. The image, host ELF, sources and original logs are hashed in input-hashes.json. objdump x86-64 disassembly and nine direct byte checks are retained, alongside original import mappings.

| Address | Meaning and evidence |
| --- | --- |
| 0x2675e08 | Outer Bink mutex wrapper. Global init at 0x5ebc19 passes it to 0x60b790. |
| 0x2675e80 | Wrapper+0x78 stores aligned internal pointer. Constructor 0x60b797-0x60b7aa sets internal=align_up(wrapper,16)=0x2675e10. |
| 0x2675e10 | HLE mutex storage, handle132 in the graph; not the guest ownership word. |
| 0x2675e18 | Internal+8, HLE condition handle133. |
| 0x2675e20 | Internal+0x10, 64-bit guest recursive ownership word. |
| 0x2675e28 | Internal+0x18, recursion depth. |

0x60baf0 loads internal=[wrapper+0x78], calls scePthreadSelf at import0x1cf4e10, and tries CAS internal+0x10 from zero to self at0x60bb1a. A successful acquire sets depth=1. Otherwise BEXTR extracts bits0..62 and compares them with self (0x60bb33-0x60bb46): matching owner increments depth, while a different owner enters0x60b900. The HLE implementation returns slot+1, with main=0x100; slot15's intended new owner is therefore0x10, not a pointer or OS TID (hle-cond-source.txt:2415-2419).

At0x60b916, r14=internal+0x10, so r14=0x2675e20 is deduced from the recorded HLE mutex/condition arguments. The leaf0x60b300 is exactly `mov (%rdi),%rax; ret`. After bounded spinning,0x60b989 locks the HLE mutex at internal+0, while0x60b98e derives condition internal+8. On the infinite path,0x60ba82 ORs bit63 into a nonzero ownership value and CASes it back. If ownership is zero,0x60baa9 instead CASes zero to self. A successful acquire sets depth1 and unlocks the HLE mutex. The wait at0x60ba68 returns to0x60ba6d and reloads through r14 at0x60ba70. Thus the application predicate is availability/acquisition of a recursive mutex; it is not a frame-ready flag. See recursive-mutex.asm and atomic-helpers.asm.

The CAS helper0x60b310 loads expected from *rsi, lock-cmpxchg writes the desired rdx, and on failure replaces *rsi with the observed word. Crucially,0x60b31a executes `sete %dl`: the low byte of rdx becomes the success boolean. Therefore the graph's rdx=0x8000000000000001 does NOT identify owner1/slot0. Other guest argument registers beyond CondWait's rdi/rsi are residual, not its logical predicate. Captured predicate=3 is the HLE condition sequence, not a guest owner. Neither the actual ownership word nor the expected-value spill at rbp-0x30 was recorded.

## Writers, wake producer and following static dependencies

The constructor0x60b7b1 initializes ownership/depth to zero. Acquire through0x60b8ac or0x60bb1a and slow CAS0x60b969/0x60baa9 writes self; slow CAS0x60b9f2/0x60ba8b preserves ownership and marks bit63. The final release is:

| Site | Operation |
| --- | --- |
| 0x60b836 | Load internal=[wrapper+0x78]. |
| 0x60b83a | Decrement depth; return if nonzero. |
| 0x60b83f-0x60b845 | Exchange internal+0x10 with zero using0x60b330. |
| 0x60b84a-0x60b84d | Test previous ownership sign bit; return if no waiter marker. |
| 0x60b856-0x60b862 | Lock internal HLE mutex, then broadcast condition internal+8. |
| 0x60b870 | Tail-call HLE mutex unlock. |

So final release first makes the guest predicate available and then must acquire the HLE mutex before broadcasting. The graph does not show a thread inside this exact release route, so this is a static dependency, not an observed blocking edge. There can also be wakeups from the shared HLE sync_changed domain on unrelated mutex unlocks; those wakeups do not increment handle133's sequence.

The direct RIP-relative inventory for global wrapper0x2675e08 has26 references: five constructor calls, nine unconditional-lock calls, one timed/try entry and eleven release calls. global-object-calls.asm disassembles each reference through its matching direct call; global-object-references.json retains addresses. This is an inventory of direct references, not a proof excluding aliases or indirect callers.

One concrete critical section acquires at0x5eda92, invokes the callback loaded from global0x2675bc0 at0x5edab6 and releases at0x5edacf. If the owner were in that section, its next dependency would be completion of that indirect callback before release. Other global release sites include0x5ebcb4,0x5ebcd8,0x5edc6f,0x5edd87,0x5edf47,0x5ee8ba,0x5efe8e,0x5f009b,0x5f014e and0x5f0ce8. None is observed as the actual producer invocation for the stalled interval. No callback address is inferred from the initial image: this global is written during runtime at0x5ebcc1.

## Cross-check against flip15 through the stop

Existing complete run only: flip15 completed65.597196s; graph95.681321s, gap30.084125s. Worker rounds14..19 are after flip15 (approximately host samples70..95). Round13 was around sample65 and before flips13..15, so is excluded from the post-flip worker table. worker-samples.csv and main-samples.csv preserve original qemu.log line numbers, PC/LR and symbolized results. Nearest preceding host-sample number is a log association, not an atomic common timestamp. Original symbols, inputs and addresses are available in postflip-samples.json.

| Slot | Existing post-flip evidence | What it establishes |
| --- | --- | --- |
| 15 | Rounds14/15/16/18: futex wait;17/19: __lll_lock_wait with LR __pthread_mutex_cond_lock. Final graph: return0x60ba6d, condition0x2675e18 sequence3/3, HLE mutex free. | Native wait/reacquire phases and final entry into the Bink recursive acquisition. It does not prove the same guest owner throughout30s. |
| 11-14 | Same sampled futex/reacquire pattern. Final return0x60bc4b; distinct conditions0x26764e8/0x2676778/0x2676a18/0x2676ca8. | Different counted-wait objects:0x60bc2f tests internal+0x10 nonzero and0x60bc4b reloads it. These are not ownership edges to the mutex waited by15. |
| 16 | Mostly clock_nanosleep; one runtime lock sample. Final HLE sceKernelUsleep(500), return0x5ebb05, entry0x5eba90. | Audio-thread sleep and runtime synchronization activity, not ownership of0x2675e20. |
| 17 | Rounds14/15 context helper with LR symbol L_fn_0x5ead10_loc_0x5eb3ef (audio sample conversion);16/19 pthread_cond_broadcast;17 lock wake;18 context helper. Final HLE inactive, last unlock0x2675b48 return0x5eb872. | Audio-related guest execution and shared-domain notification activity. No sample identifies broadcast of guest condition0x2675e18 or ownership of the global Bink mutex. |
| Main | Guest labels in0x6eb860,0x78c690,0x784870,0x77d2d0 and0x736300 among mixed runtime/OS samples. Final last HLE unlock0x129c9a98 return0x6dee90. | Main activity continues; no captured call chain or owner-word observation connects it as owner/producer of the blocked mutex. |

Slots11-14 and17 share entry0x60b6d0, but that is a generic trampoline:0x60b6db loads a per-thread descriptor and0x60b73b calls its callback. Equal entry functions therefore do not establish equal jobs or equal dependencies. The graph records no descriptor/callback argument. Thread6150 has slot=-1 and is distinct from recorded guest main6147; its sleeping samples are excluded from guest-main activity (the run also has a diagnostic monitor). A slot=-1 value alone does not establish a guest-main identity.

The prior +3136153 aggregate guest blocks during approximately29s remains evidence of activity somewhere, not of progress by the mutex owner or the rendering dependency. WG_THREAD calls=134372 counts all HLE activations for that slot, including nesting; it does not mean134372 condition waits. since_s=0.000021 dates the most recent phase transition, not a21us total logical wait. Per-domain snapshots are not globally simultaneous. No runtime mutex cycle is captured, but the guest recursive ownership edge is outside that graph. Hence the earlier free-HLE-mutex interpretation must not be extended to mean the guest recursive mutex was free.

## Concrete evidence limit

The remaining dynamic edge is: slot15 -> owner of guest word0x2675e20 -> owner's current guest call chain/dependency. The existing logs contain neither that word/depth nor slot15's expected-value spill/caller stack nor an address-specific history of acquire/release/broadcasts. HOST_TSAMPLE records host PC/LR and selected host registers; the optional guest-stack dump is explicitly disabled in main.c. The graph stores only HLE arguments and per-domain HLE ownership. A raw initial image cannot substitute for runtime memory. Residual rdx loses the owner byte through SETE. Consequently an owner slot, missed wake, owner exit, circular guest dependency or sustained slow callback cannot be distinguished from these samples. No further run or instrumentation was made or proposed as an executed step.

Validation was offline only: original input hashes, exact instruction-byte assertions, objdump of each26 direct reference, import-name cross-check, and ELF symbolization of all captured post-flip PCs/LRs. No new build or gameplay result is claimed; the already compiled/executed baseline remains the source of runtime observations. This delivery is the result table and the concrete missing-data boundary.
