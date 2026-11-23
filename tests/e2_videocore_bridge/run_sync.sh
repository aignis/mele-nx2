#!/bin/bash
set -euo pipefail
root=$(cd "$(dirname "$0")/../.." && pwd)
bench=${1:?pass the tier2-final benchmark directory}
out=${2:?pass a persistent output directory}
mkdir -p "$out"; cd "$root"
cc=aarch64-linux-gnu-gcc
flags=(-static -no-pie -O2 -pthread -ffunction-sections -fdata-sections -DLIFT_VIDEOCORE -I runtime/switch/source)
src=(runtime/switch/source/lift_videocore_bridge.c runtime/switch/source/lift_render_job.c)
"$cc" "${flags[@]}" tests/e2_videocore_bridge/test_sync.c "${src[@]}" -o "$out/sync"
"$cc" "${flags[@]}" tests/e2_t7d/vc_heap_bridge.c runtime/switch/source/lift_heap.c runtime/switch/source/lift_heap_core.c "${src[@]}" -o "$out/heap"
"$cc" "${flags[@]}" tests/e2_videocore_bridge/test_sync_fiber.c "${src[@]}" "$bench/build/lift_threads.o" "$bench/tier2-tests/threads.o" "$bench/build/guest_context.o" "$bench/build/guest_context_asm.o" "$bench/build/lift_cpu_fault.o" -Wl,--gc-sections -o "$out/fiber"
for test in sync fiber; do
  if pgrep -x qemu-aarch64-st >/dev/null; then echo QEMU_BUSY >&2; exit 2; fi
  timeout 30s qemu-aarch64-static "$out/$test"
done
for tier in 0 1; do
  if pgrep -x qemu-aarch64-st >/dev/null; then echo QEMU_BUSY >&2; exit 2; fi
  ME1_FAST_TIER2="$tier" timeout 30s qemu-aarch64-static "$out/heap" | tee "$out/heap-$tier.log"
  grep '^NOTIFY ' "$out/heap-$tier.log" > "$out/heap-$tier.notifications" || true
done
cmp "$out/heap-0.notifications" "$out/heap-1.notifications"
echo VC_SYNC_HEAP_MATCH
