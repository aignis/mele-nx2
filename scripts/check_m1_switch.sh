#!/bin/bash
set -euo pipefail
wt=$(cd "$(dirname "$0")/.." && pwd)
out=$(realpath -m "$1");mkdir -p "$out"
source /opt/devkitpro/devkita64.sh
export DEVKITPRO=/opt/devkitpro
$DEVKITPRO/devkitA64/bin/aarch64-none-elf-g++ -std=gnu++23 -O2 -g -w -ffunction-sections -mcpu=cortex-a78c+crypto -mtp=soft -fPIE -I/opt/devkitpro/portlibs/switch2/include -I/opt/devkitpro/libounce/include -I/opt/devkitpro/libnx/include -I$wt/renderer/replay -I$wt/third_party/shadps4_shader/include -D__SWITCH__ -DLIFT_GFX=1 -c $wt/renderer/replay/me1_replay.cpp -o $out/me1_replay.o
$DEVKITPRO/devkitA64/bin/aarch64-none-elf-gcc -O2 -D__SWITCH__ -DLIFT_GFX -DLIFT_NOLOG -DLIFT_TRACE_RING=0 -I/opt/devkitpro/libounce/include -I/opt/devkitpro/libnx/include -I$wt/runtime/switch/source -c $wt/runtime/switch/source/lift_nro_io.c -o $out/lift_nro_io.o
aarch64-linux-gnu-gcc -O2 -ffunction-sections -fdata-sections -D__SWITCH__ -DLIFT_GFX -DLIFT_NOLOG -DLIFT_TRACE_RING=0 -I$wt/runtime/switch/test/mock -I$wt/runtime/switch/source -Wl,--gc-sections,--wrap=fopen,--wrap=fclose $wt/runtime/switch/test/test_movie_fallback.c -o $out/ram-counters
qemu-aarch64-static -L /usr/aarch64-linux-gnu $out/ram-counters
echo M1_SWITCH_OBJECTS_RAM_PASS
