#!/bin/bash
set -euo pipefail
root=$(cd "$(dirname "$0")/../.." && pwd)
out=${1:-/tmp/e2-t4-tests}
mkdir -p "$out"
cd "$root"
cc=aarch64-linux-gnu-gcc
common=(-O2 -static -ffunction-sections -fdata-sections -I tests/e2_t4 -I tests/e2_t4/stub -I runtime/switch/source)
"$cc" "${common[@]}" tests/e2_t4/test_counters.c runtime/switch/source/lift_ceiling.c runtime/switch/source/lift_job_memory.c -Wl,--gc-sections -o "$out/counters"
"$cc" "${common[@]}" tests/e2_t4/test_sink.c runtime/switch/source/lift_ceiling.c runtime/switch/source/lift_render_job.c -Wl,--gc-sections -o "$out/sink"
timeout 15s qemu-aarch64-static "$out/counters"
timeout 15s qemu-aarch64-static "$out/sink"

export DEVKITPRO=/opt/devkitpro
source "$DEVKITPRO/devkita64.sh"
config_rule=$'e2_print_memtrace:\n\t@printf "%s\\n" "$(MEMTRACE)"'
config=$(make -s -f runtime/switch/Makefile.runtime-lift GFX=1 CEILING_SINK=1 --eval "$config_rule" e2_print_memtrace)
if [[ "$config" != 0 ]]; then echo "MEMTRACE config failed: $config" >&2; exit 1; fi
normal=$(make -s -f runtime/switch/Makefile.runtime-lift GFX=1 CEILING_SINK=0 --eval "$config_rule" e2_print_memtrace)
explicit=$(make -s -f runtime/switch/Makefile.runtime-lift GFX=1 CEILING_SINK=1 MEMTRACE=1 --eval "$config_rule" e2_print_memtrace)
if [[ "$normal" != 1 || "$explicit" != 1 ]]; then echo "MEMTRACE non-ceiling/override failed: $normal/$explicit" >&2; exit 1; fi
echo E2_T4_CEILING_MEMTRACE_PASS
