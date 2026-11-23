#!/bin/bash
set -euo pipefail
root=$(cd "$(dirname "$0")/../.." && pwd)
build=${1:?host build directory required}
imports=${2:?generated import directory required}
out=${3:-/tmp/e2-fast-libc-tests}
mkdir -p "$out"
cd "$root"
cc=aarch64-linux-gnu-gcc
"$cc" -static -no-pie -O2 -fshort-wchar tests/e2_fast_libc/contract.c runtime/switch/source/lift_fast_libc.c "$build/sw_libc_shims.o" "$build/lift_heap.o" "$build/lift_heap_core.o" -o "$out/contract"
"$cc" -static -no-pie -O2 -I runtime/bare tests/e2_fast_libc/trampoline_test.c tests/e2_fast_libc/trampoline_test.S runtime/switch/source/lift_fast_libc.c "$build/sw_trampoline.o" "$build/lift_dispatch_support.o" "$build/guest_context.o" "$build/guest_context_asm.o" "$build/lift_cpu_fault.o" -o "$out/trampoline"
"$cc" -static -no-pie -O2 -ffunction-sections -fdata-sections -DME1_HOST_BENCH -I runtime/bare -I "$imports" tests/e2_fast_libc/import_map_test.c runtime/switch/source/lift_dispatch.c runtime/switch/source/lift_fast_libc.c -Wl,--gc-sections -o "$out/map"
for t in contract trampoline map; do timeout 15s qemu-aarch64-static "$out/$t"; done
E2_TEST_HEAP_ZERO=1 timeout 15s qemu-aarch64-static "$out/contract"
