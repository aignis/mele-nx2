# E1 verdict — does ME1 run under a PS4 HLE at all?

**Date:** 2026-11-17 · **Host:** Windows 11, RTX 2080 Ti, Vulkan 1.4.341 · **Emulator:** shadPS4 v0.21.0 (release, `11557f2`)
**Input:** `out/ME1.canonical.elf` as `eboot.bin`, `app_root = C:\src\games\me1` (junctions to the dump's `BioGame`, `sce_sys`, `sce_module`)

## Verdict

**Partially passed — and the partial result is more useful than a pass.**

What is proven:

| Check | Result | Evidence |
|---|---|---|
| Our rebuilt ELF is accepted by a real PS4 loader | ✅ | `IsSelfFile: Not a SELF file` (plain ELF), then normal load |
| Title / metadata | ✅ | `Game id: CUSA19500 Title: Mass Effect™ Legendary Edition`, `SDK 0x8008000` |
| Imports resolve against a PS4 HLE | ✅ | `Core.Linker` resolves 108 modules / 57 libraries; stubs fall back with warnings |
| GNM device path | ✅ | `sceGnmMapComputeQueue: ASC pipe 0 queue 0 → vqueue 1`, presenter initialised, `VK_KHR_swapchain` enabled |
| VideoOut path | ✅ | `sceVideoOutAddFlipEvent: handle = 1` |
| Real GPU work | ✅ | 913 distinct residency ranges (buffer/texture cache), 913 render log lines |
| Threads / memory behaviour | ✅ | 63–72 threads, 3.0 → 3.3 GB RSS, CPU-seconds rising 27 → 85 over 150 s |
| **A presented frame** | ❌ | **`sceVideoOutSubmitFlip` is never called** in 150 s; window stays white |

So: **ME1 loads, initialises graphics and does heavy GPU-side work, but stalls before its first present.**

## Where it stalls: the startup suspects

`CommonStub` and library errors seen during that window, in order of likely impact:

| Missing / stubbed function | NID | Why it can hang startup |
|---|---|---|
| `sceLibcMspaceCreate` (libc) | `-hn1tcVHq5Q` | returns 0 → the game's allocator may retry forever |
| `__cxa_guard_acquire` (libc++) | `3GPpjQdAMTw` | returns 0 ("not initialised") → static-init guard loop; called repeatedly at the same two addresses |
| `_ZN3sce4Json12MemAllocatorC2Ev`, `Json11InitializerC1Ev`, `initialize()` | `-hJRce8wn1U`, `cK6bYHf-Q5E`, `Cxwy7wHq4J0` | engine config (Json2) never initialised |
| `_sceKernelSetThreadAtexitCount/Report` | `pB-yGZ2nQ9o`, `WhCc1w3EhSI` | thread teardown bookkeeping |
| `sceKernelGetSanitizerNewReplaceExternal` | `bnZxYgAFeA0` | allocator hook |
| `vprintf` | `GMpvxPFW924` | debug output |

The repeated `__cxa_guard_acquire` at the same two return addresses is the classic "guard never becomes initialised" loop.

## Why this is good news for the Switch 2 port

1. **The ELF we build is loadable.** The SELF block-table rebuild is validated by a third-party loader, not just by our own tools.
2. **ME1's GNM usage is compatible with a GNM→Vulkan renderer in principle.** That is exactly the layer we plan to port to OunceVK (E4): the risk that UE3 issues GNM in a way no Vulkan translation survives just dropped a lot.
3. **The list of blockers is short and cheap**: mspace allocator, C++ guards, Json2 init, atexit counters. Those are the same functions our HLE has to implement correctly — and they are 20–30 NIDs, not 200.

## What it does **not** prove

- **Nothing about the CPU path.** shadPS4 executes the guest's x86-64 natively, because the host is x86-64. Switch 2 is ARM64: that code cannot run there at all. The lifter (or a JIT) is still mandatory and still unbuilt.
- **Nothing about performance** on A78 cores.
- **Nothing about Horizon**: shadPS4's host layer is Windows/Linux (SDL3, desktop Vulkan, POSIX); none of it exists on libnx/libounce.

## Build note (local shadPS4 tree)

`C:\src\shadPS4` builds with clang-cl 23 up to 556/2398 targets, then fails in `externals/libressl` with
`be32toh` / `htobe32` / `le32toh` / `htole32` undeclared (`crypto_internal.h` expects `<endian.h>`,
which Windows does not have). Fix path: neutralise the `HAVE_ENDIAN_H` / `HAVE_LITTLE_ENDIAN`
definitions in libressl's CMake check, or add a `_WIN32` fallback to `_byteswap_*` in
`crypto_internal.h`. Not blocking E1 (the release binary is enough); needed only when we want an
instrumented build (shader dumps, patched HLE, custom logging).

## Next actions, in order

1. **Get the first frame**: patch the six stubs above in a local shadPS4 build (or upstream them) and re-run.
   Success = `sceVideoOutSubmitFlip` appears and the window shows the BioWare/EA intro or the menu.
2. **Capture a reference frame** for the renderer comparison later (`docs/evidence/`).
3. **Start the CPU path in parallel**: PS4Recomp lifter over `ME1.canonical.elf` (coverage + `analyze`), because that is the actual Switch 2 gate (E2), not E1.
