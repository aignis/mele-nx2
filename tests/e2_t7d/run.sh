#!/bin/bash
set -euo pipefail
root=$(cd "$(dirname "$0")/../.." && pwd)
bench=${1:?tier2 bench directory required}
bench=$(cd "$bench" && pwd)
out="$bench/tier2-tests"; mkdir -p "$out" "$bench/scratch"; export TMPDIR="$bench/scratch"; cd "$root"
cc=aarch64-linux-gnu-gcc
"$cc" -static -no-pie -O2 -fshort-wchar tests/e2_t7d/contract.c runtime/switch/source/lift_fast_libc.c "$bench/build/sw_libc_shims.o" "$bench/build/lift_heap.o" "$bench/build/lift_heap_core.o" runtime/bare/libm_shims.c -I runtime/bare -lm -o "$out/contract"
"$cc" -static -no-pie -O2 -ffunction-sections -fdata-sections -DME1_HOST_BENCH -I runtime/bare -I "$bench/artifacts/out/codex-imports/final" tests/e2_t7d/map.c runtime/switch/source/lift_dispatch.c runtime/switch/source/lift_fast_libc.c -Wl,--gc-sections -o "$out/map"
"$cc" -static -no-pie -O2 -I runtime/bare tests/e2_t7d/trampoline_test.c tests/e2_t7d/trampoline_test.S runtime/switch/source/lift_fast_libc.c "$bench/build/sw_trampoline.o" "$bench/build/lift_dispatch_support.o" "$bench/build/guest_context.o" "$bench/build/guest_context_asm.o" "$bench/build/lift_cpu_fault.o" -o "$out/trampoline"
/opt/devkitpro/devkitA64/bin/aarch64-none-elf-objcopy --redefine-sym call_guest_thread=unused_call_guest_thread "$bench/build/sw_threads_asm.o" "$out/threads.o"
"$cc" -static -no-pie -O2 -ffunction-sections -fdata-sections tests/e2_t7d/fibers.c tests/e2_t7d/trampoline_test.S runtime/switch/source/lift_fast_libc.c "$bench/build/sw_trampoline.o" "$bench/build/lift_dispatch_support.o" "$bench/build/lift_threads.o" "$out/threads.o" "$bench/build/guest_context.o" "$bench/build/guest_context_asm.o" "$bench/build/lift_cpu_fault.o" -Wl,--gc-sections -o "$out/fibers"
for t in contract map trampoline fibers; do
 if pgrep -x qemu-aarch64-st >/dev/null; then echo QEMU_BUSY >&2; exit 2; fi
 timeout 30s qemu-aarch64-static "$out/$t"
done
