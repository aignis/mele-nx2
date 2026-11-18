# QEMU TCG overhead: native x86-64 vs QEMU AArch64 (2026-11-18)

Same C kernels (`bench_core.h`), same clang 23.1.5, `-O2 -fno-builtin`, same iteration
counts. The checksums are identical on both sides, so both did the same work.

- (a) arith: 300,000,000 iterations of a 64-bit LCG + xor/shift/add mix (one dependency chain).
- (b) copy: 64 MiB copied word by word, 4 passes (256 MiB moved), plain C loop, no libc memcpy.

Native: `native_x64.exe`, Windows x86-64, timed with `QueryPerformanceCounter`.
QEMU: `bare_a64.elf` booted like the runtime: `qemu-system-aarch64 -M virt -cpu max -m 512
-semihosting-config enable=on,target=native -kernel`. MMU on with RAM as Normal write-back
(same block layout as the runtime), timed with `CNTVCT_EL0` (`CNTFRQ_EL0` = 1 GHz), result
printed over semihosting.

## Results (3 runs each, median in bold)

| Kernel | Native x86-64 | QEMU AArch64 (TCG) | Slowdown |
|---|---|---|---|
| (a) arith, 300 M iters | 330.1 / **331.8** / 338.4 ms | 1032.6 / **1079.7** / 1110.6 ms | **3.3×** |
| (b) copy, 64 MiB × 4 | 39.9 / **40.4** / 42.4 ms (≈6.3 GB/s) | 639.0 / **643.7** / 835.2 ms (≈0.40 GB/s) | **15.9×** |

Checksums (identical on both): arith `0xee0aca9ec9d7e8ce`, copy `0x4abaff80e6ba8cb2`.

## Reading

- Simple integer ALU code in a tight loop loses about 3× under TCG.
- Memory traffic loses about 16×: every guest load/store goes through QEMU's softmmu TLB
  lookup, and the host can no longer use its own wide SIMD copies at full speed. The runtime
  is heavy on `memcpy`/`memset` (the `[prof]` lines show `memcpy` as the top crossing), so
  memory-bound phases such as asset loading pay the larger factor.
- These are lower bounds for the runtime: they leave out the HLE crossings, the cooperative
  scheduler and the semihosting file I/O, which only exist in the QEMU test bench.

## Caveats

- Single QEMU instance, nothing else running in QEMU at the time.
- The QEMU timing assumes the virtual counter tracks host time (TCG without `-icount` does).
- The compiler is free to vectorise the copy loop differently per target; the C source and
  the flags are the same.

## Reproduce

    powershell -NoProfile -ExecutionPolicy Bypass -File bench/tcg/run.ps1 -Iters 300000000 -Runs 3

It builds `out/bench-tcg/native_x64.exe` and `out/bench-tcg/bare_a64.elf`, runs each 3 times
and prints the `arith_us` / `copy_us` lines. It refuses to start QEMU if another QEMU is
already running. Build artifacts stay in `out/` and are not committed.
