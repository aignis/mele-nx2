#!/bin/bash
set -euo pipefail
root=$(cd "$(dirname "$0")/../.." && pwd)
out=${1:-"$HOME/e2-t8-bridge/videocore-tests"}
mkdir -p "$out"
cd "$root"
if pgrep -x qemu-aarch64-st >/dev/null; then echo QEMU_BUSY >&2; exit 2; fi
cc=aarch64-linux-gnu-gcc
flags=(-static -O2 -DLIFT_VIDEOCORE -Iruntime/switch/source)
"$cc" "${flags[@]}" tests/e2_videocore_bridge/test_fast.c runtime/switch/source/lift_fast_libc.c -o "$out/fast"
"$cc" "${flags[@]}" tests/e2_videocore_bridge/test_heap.c runtime/switch/source/lift_heap.c runtime/switch/source/lift_heap_core.c -o "$out/heap"
"$cc" "${flags[@]}" -pthread tests/e2_videocore_bridge/test_queue.c runtime/switch/source/lift_videocore_bridge.c runtime/switch/source/lift_render_job.c -o "$out/queue"
"$cc" "${flags[@]}" -pthread tests/e2_videocore_bridge/test_pairs.c runtime/switch/source/lift_videocore_bridge.c runtime/switch/source/lift_render_job.c -o "$out/pairs"
"$cc" "${flags[@]}" -DLIFT_VIDEOOUT_TEST runtime/switch/test/test_videoout.c runtime/switch/source/lift_videoout.c tests/e2_videocore_bridge/test_videoout_mock.c -o "$out/videoout"
for t in fast heap queue pairs videoout; do
  if pgrep -x qemu-aarch64-st >/dev/null; then echo QEMU_BUSY >&2; exit 2; fi
  timeout 15s qemu-aarch64-static "$out/$t"
done
