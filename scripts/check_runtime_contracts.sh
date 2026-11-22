#!/bin/bash
# Real fiber switch + HLE return and reentrant render sink regressions on AArch64/Linux.
set -euo pipefail
root=$(cd "$(dirname "$0")/.." && pwd)
build=$(realpath -m "$1"); mkdir -p "$build"; cd "$build"
src=$root/runtime/switch/source
tests=$root/runtime/switch/test/contracts
flags=(-static -O1 -g -I"$src" -I"$root/runtime/bare" -I"$root/out/codex-imports/final")
for mode in before after; do
    dispatch=$src/lift_dispatch.c; spans=$src/lift_render_job.c; expected=fixed
    if [[ $mode == before ]]; then
        "/mnt/c/Program Files/Git/cmd/git.exe" -C "$(wslpath -w "$root")" show caaefc3:runtime/switch/source/lift_dispatch.c > dispatch-before.c
        "/mnt/c/Program Files/Git/cmd/git.exe" -C "$(wslpath -w "$root")" show caaefc3:runtime/switch/source/lift_render_job.c > spans-before.c
        dispatch=dispatch-before.c; spans=spans-before.c; expected=bug
    fi
    aarch64-linux-gnu-gcc "${flags[@]}" "$tests/test_shim_ret.c" "$tests/stubs.c" "$dispatch" "$src/lift_threads.c" "$root/runtime/bare/threads.S" "$root/runtime/bare/guest_context.c" "$root/runtime/bare/guest_context.S" -o shim-$mode
    aarch64-linux-gnu-gcc "${flags[@]}" "$tests/test_span_reentrancy.c" "$spans" -o spans-$mode
    timeout 30 qemu-aarch64-static shim-$mode "$expected" > shim-$mode.txt
    timeout 20 qemu-aarch64-static spans-$mode reentry "$expected" > spans-reentry-$mode.txt
    timeout 20 qemu-aarch64-static spans-$mode carry "$expected" > spans-carry-$mode.txt
    grep '^PASS' shim-$mode.txt spans-reentry-$mode.txt spans-carry-$mode.txt
done
source /opt/devkitpro/devkita64.sh
export DEVKITPRO=/opt/devkitpro
for unit in lift_dispatch lift_render_job; do
    "$DEVKITPRO/devkitA64/bin/aarch64-none-elf-gcc" -O2 -D__SWITCH__ -DLIFT_NOLOG -mcpu=cortex-a78c+crypto -mtp=soft -fPIE -I"$DEVKITPRO/libnx/include" -I"$DEVKITPRO/libounce/include" -I"$src" -I"$root/runtime/bare" -I"$root/out/codex-imports/final" -c "$src/$unit.c" -o "$unit-switch.o"
done
echo RUNTIME_CONTRACTS_PASS
