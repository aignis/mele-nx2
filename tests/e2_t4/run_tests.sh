#!/bin/bash
set -euo pipefail
root=$(cd "$(dirname "$0")/../.." && pwd)
out=${1:-/tmp/e2-t4-tests}
mkdir -p "$out"
cd "$root"
cc=aarch64-linux-gnu-gcc
common=(-O2 -static -ffunction-sections -fdata-sections -I tests/e2_t4/stub -I runtime/switch/source)
"$cc" "${common[@]}" tests/e2_t4/test_counters.c runtime/switch/source/lift_ceiling.c runtime/switch/source/lift_job_memory.c -Wl,--gc-sections -o "$out/counters"
"$cc" "${common[@]}" tests/e2_t4/test_sink.c runtime/switch/source/lift_ceiling.c runtime/switch/source/lift_render_job.c -Wl,--gc-sections -o "$out/sink"
timeout 15s qemu-aarch64-static "$out/counters"
timeout 15s qemu-aarch64-static "$out/sink"
