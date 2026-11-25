# T40: translated-store ownership, with a proven host-writer blocker

Base: `ad4b4a71f0f16dbad3252dcfc5f277a14500013a`. The nine imported renderer/contract files are byte-identical to `6838e110`; see `integration-provenance.json`.

This closes the translated-store experiment and identifies a concrete remaining writer. It is **not eligible for E2 native graphics composition**: actual `scePadReadState` still overwrites 120 guest bytes under IO4 without participating in ownership. The real Vulkan negative reproduces the loss. `ME1_NATIVE_2CORE=1` therefore stops at an explicit proof gate. No NRO was built, uploaded or promoted. The old exact-B1 object gate also remains; a future complete cut must certify the new corpus, rather than bypass either check.

## Translation and architectural state

`tools/rewrite_guest_stores.py` first checks all 466 source hashes against the sealed ad4 B1 manifest, symbolizes numeric branches and replaces each non-SP store with a call to a deduplicated out-of-line thunk. The final corpus has 3,766,554 instrumented sites and 330 corpus forms; `call_guest_cb` contributes one additional 8-byte guest-stack writer, for 331 forms. SP-only stores address the host stack and are excluded. Stores into the current OS owner's ABI2 context are checked at runtime and bypass the guest provider; other unknown pointers abort. The site count includes those private-context stores, not only guest-memory stores.

All supported operations present in this exact corpus are covered: STR/STRB/STRH, STLR/STLRB/STLRH, LDADDAL, SWPAL, CASAL and CASPAL, including Q stores and indexed addresses. Unsupported opcodes, address forms and writeback fail generation. The independent audit reconstructs every original instruction, label and directive and checks that no non-SP store remains in the generated units. All 2,070,794 existing DMB instructions retain their original order. This preserves the ad4 B1 RBP base/index coverage, including code_018.s / guest PC `0x110912`; it does not reinterpret RBP as a frame pointer.

Each real thunk saves all 31 GPRs, 32 Q registers, NZCV, FPCR and FPSR; computes the effective address from the saved state; acquires the full byte span; restores state; executes the unchanged store/RMW; preserves its output registers; releases; and restores post-store state. The caller saves both IP0/IP1 and LR so distant linker veneers may clobber x16/x17. This also preserves CASPAL failure outputs and LDADD results. The final AArch64 ABI run passes normal state/data preservation, zero-provider rejection, unknown-pointer rejection, rejection while IO4 is held (before entering the provider), and owner-private context bypass. AArch64 ABI tests deliberately poison both IP registers and SIMD/flags in the C provider. They compare 800-byte snapshots, including SP.

`lift_guest_store_acquire` converts the actual host arena pointer to its normalized guest byte offset, validates the whole overflow-safe size (no page truncation), asserts that no HLE/service mutex is held and rejects zero/invalid provider tokens before the store. The only non-guest exception is the current owner's private context. Between acquire and release the thunk runs the original instruction and private stack saves; it invokes no HLE, guest callback, renderer operation or yield. The imported provider is the fixed interval table, not a command-processor RPC in production.

## Real generated ARM store against real Vulkan readback

`tests/t40_guest_store/build_vulkan.py` reuses the T37 compiled video_core/VMA/lavapipe bank and its real MemoryManager::TryWriteBacking. The observation hooks pause the physical backing memcpy after the download already owns the interval. The actual generated ARM64 block for `0x110912` executes in a QEMU child with the same shared backing inode mapped twice. A small test-only socket transports acquire/release to the **real** provider in the Vulkan process. The child executes the store itself; neither side substitutes a C copy for it.

Both virtual aliases request the same canonical guest interval. The production Switch overlay exposes one flat arena, with physical guest identity equal to its guest offset; it has no general alias remapping table. The fixture explicitly supplies the same identity for two real Linux mappings. This proves matching normalized identities through the actual physical backing copy, not support for arbitrary future guest remappings.

- Reserved, unaligned offset 0x54: both aliases retain all 16 bytes `a0..af`; exit 0.
- Reserved, offset 0xff8: the whole 16-byte span crosses a 4 KiB page boundary and survives through both aliases; exit 0.
- Same cross-page generated block without reservation: exactly 16 wrong bytes; exit 42.
- Actual unmodified `me1_io_hle("scePadReadState")`: exactly 120 wrong bytes; exit 42.

The resource is 8192 bytes. Final whole-buffer SHA256 must match the GPU pattern plus expected guest output in positive cases. Both aliases perform one acquire/release each. Logs, final/expected buffers, commands and hashes are preserved. The adversarial test covers the real buffer path; texture ownership is imported unchanged from T37, whose existing checks remain separate evidence.

## Exact remaining writer

`runtime/switch/source/lift_hle_io.c`: `me1_io_hle` takes IO4, calls `io_hle_locked` -> `pad_call` -> `fill_pad_data(guest + rsi, ...)`. `fill_pad_data` clears and fills `ME1_PAD_DATA_SIZE` (120) bytes without a lease. `pending-host-writer.json` pins the source hash and lines. The negative executes this production C implementation, not a stand-in writer. IO4 serializes pad state but does not exclude generated guest stores or GPU writeback.

Acquiring a possibly blocking lease inside `fill_pad_data` would violate the imported lock-order contract. A follow-up must reserve output before taking IO4, or snapshot owner-private data under IO4 and commit outside it, and audit the remaining synchronous/asynchronous host writers. This report does not claim that fixing pad alone closes the global host-writer inventory.

## Checks and reproducibility

Production SDK: all 466 rewritten sources, all 331 real thunks, the C helper and callback assembly compile with Cortex-A78C and soft TLS. The 469-member archive has no hardware TPIDR_EL0 read or forbidden ISA in the inherited Switch audit. A separate negative rejects `LIFT_GUEST_STORE_CPU_ONLY` in any `__SWITCH__` thunk assembly. `store-manifest.json`, `final-object-manifest.json` and `final-writer-audit.json` pin the complete source/object coverage. The QEMU object set differs only in two timer instruction bytes in code_006.o (CNTPCT -> CNTVCT); production objects retain CNTPCT.

Generate using the accepted B1 sources:

```sh
python3 -B tools/rewrite_guest_stores.py /home/icasula/e1-t22-two-core-evidence/b1/sources NEW_CORPUS --inventory docs/reports/t22-switch-two-core/b1-source-manifest.json
python3 -B tests/t40_guest_store/audit_corpus.py /home/icasula/e1-t22-two-core-evidence/b1/sources NEW_CORPUS NEW_AUDIT.json
python3 -B tests/t40_guest_store/run.py NEW_ABI_OUTPUT
python3 -B tests/t40_guest_store/build_vulkan.py NEW_VULKAN_OUTPUT
```

The Vulkan runner explicitly depends on the retained T37 bank `/home/icasula/e3-t37-readback-20261125b` and current T40 generated corpus/ABI fixtures. It preserves the exact prior link graph; run it without another QEMU process. The command records identify every dependency. Native waits, semaphores, sync/owner locks, service locks and callback reentry were repeated serially; see `wait-results.json`, `control-summary.json` and the component archive (native waits 3 runs, semaphores 21 cases, locks 24 controls, services 30 controls, callback reentry 3 controls).

## QEMU boot scope

The full 466-object instrumented corpus is linked against an explicit CPU-only thunk implementation for the existing VC mock/paced-silent-audio boot gate. It still executes every new call site and original store/RMW, including 272 actual linked guest-store veneers and the callback-stack hook, but it does **not** call the real reservation provider. The startup log records `HOST_GUEST_STORE_MODE cpu_only=1 actual_graphics=0`. Both Make and the generated assembly prevent this bypass from becoming a Switch or real-graphics binary. The slow real-provider path is tested separately in the ABI and Vulkan regressions above.

The bank preparation adds the existing E2 progress sampler and line-buffered stdout; `game-source-equivalence.json` records the exact bank/source differences. Its core thread, lock, libc and callback sources are otherwise byte-identical. The Make copy uses equivalent escaped BOM/CR sed patterns, while the committed Make retains its original recipe bytes. The two-CPU gate passes: IME opens at 1110.298 s, finishes with first flip / endstatus=0 and controlled exit 124 at 1115.333 s; 31 native launches, 21 periodic Cross presses, zero recorded errors and zero overlapping QEMU processes. `game-result.json` pins the ELF and image. The conservative per-store instrumentation is a correctness experiment with substantial call/veneer overhead; these timings are not a menu FPS measurement. It cannot certify full-game host-writer coverage, Horizon/NVK, weak ARM hardware ordering, menu FPS or the performance cost of per-store leases. E2 must keep graphics native2 composition blocked until the identified writer and the remaining host inventory are closed.
