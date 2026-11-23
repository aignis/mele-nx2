#!/bin/bash
set -euo pipefail
root=$(cd "$(dirname "$0")/../.." && pwd)
gitdir=${1:?pass the shared repository git directory}
out=${2:?pass a persistent output directory}
mkdir -p "$out"
git --git-dir="$gitdir" archive 70ce88ae33ce38541333a3ecad8fb90a3f25184b \
  runtime/switch/source/lift_videocore_bridge.c runtime/switch/source/lift_videocore_bridge.h \
  runtime/switch/source/lift_videocore_abi.h runtime/switch/source/lift_videocore_invalidate.h \
  runtime/switch/source/lift_render_job.c runtime/switch/source/lift_render_job.h |
  tar -x -C "$out" --strip-components=3
cd "$root"
aarch64-linux-gnu-gcc -static -O2 -pthread -DLIFT_VIDEOCORE -I "$out" -I runtime/switch/source \
  tests/e2_t7d/vc_heap_bridge.c runtime/switch/source/lift_heap.c runtime/switch/source/lift_heap_core.c \
  "$out/lift_videocore_bridge.c" "$out/lift_render_job.c" -o "$out/heap"
for tier in 0 1; do
  if pgrep -x qemu-aarch64-st >/dev/null; then echo QEMU_BUSY >&2; exit 2; fi
  ME1_FAST_TIER2="$tier" timeout 30s qemu-aarch64-static "$out/heap" | tee "$out/tier$tier.log"
  grep '^NOTIFY ' "$out/tier$tier.log" > "$out/tier$tier.notifications"
done
cmp "$out/tier0.notifications" "$out/tier1.notifications"
echo VC_TIER2_ON_OFF_MATCH
