#!/bin/bash
set -euo pipefail
root=$(cd "$(dirname "$0")/../.." && pwd)
bench=${1:?persistent host bench directory required}
bench=$(cd "$bench" && pwd)
if pgrep -x qemu-aarch64-st >/dev/null; then echo QEMU_BUSY >&2; exit 2; fi
cc=aarch64-linux-gnu-gcc
"$cc" -O2 -w -fshort-wchar -DME1_HOST_BENCH -DME1_HOST_ROOT="\"$bench/\"" \
    -I"$root/runtime/bare" -I"$root/runtime/switch/source" -I"$bench/artifacts/out/codex-imports/final" \
    -I"$bench/artifacts/out/pd3-gen" -I"$bench/artifacts/out/lift-gen" \
    -c "$bench/build/sw_libc_shims.c" -o "$bench/fios-sw_libc_shims.o"
"$cc" -static -O2 -ffunction-sections -fdata-sections -DME1_HOST_BENCH -DLIFT_VIDEOCORE \
    -I"$root/runtime/bare" -I"$root/runtime/switch/source" -I"$bench/artifacts/out/codex-imports/final" \
    "$root/tests/e2_videocore_bridge/test_fios_real.c" "$root/runtime/switch/source/lift_dispatch.c" \
    "$root/runtime/switch/source/lift_fast_libc.c" "$root/runtime/bare/libm_shims.c" "$bench/fios-sw_libc_shims.o" -lm -Wl,--gc-sections -o "$bench/fios-real"
if pgrep -x qemu-aarch64-st >/dev/null; then echo QEMU_BUSY >&2; exit 2; fi
cd "$bench"
timeout 30s qemu-aarch64-static ./fios-real
