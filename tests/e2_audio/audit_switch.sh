#!/bin/bash
set -euo pipefail
root=$(cd "$(dirname "$0")/../.." && pwd)
tmp=$(mktemp -d); trap 'rm -rf "$tmp"' EXIT
cc=/opt/devkitpro/devkitA64/bin/aarch64-none-elf-gcc
objdump=/opt/devkitpro/devkitA64/bin/aarch64-none-elf-objdump
flags=(-O2 -Wall -Wextra -Werror -mcpu=cortex-a78c+crypto -mtp=soft -fPIE -D__SWITCH__ -I/opt/devkitpro/libounce/include -I/opt/devkitpro/libnx/include -I"$root/runtime/switch/source" -I"$root/runtime/bare")
"$cc" "${flags[@]}" -fshort-wchar -DME1_AUDIO -c "$root/runtime/switch/source/lift_hle_io.c" -o "$tmp/hle-on.o"
"$cc" "${flags[@]}" -fshort-wchar -c "$root/runtime/switch/source/lift_hle_io.c" -o "$tmp/hle-off.o"
"$cc" "${flags[@]}" -c "$root/runtime/switch/source/lift_audio_sw2.c" -o "$tmp/sw2.o"
"$cc" "${flags[@]}" -c "$root/runtime/switch/source/lift_audio_core.c" -o "$tmp/core.o"
"$cc" "${flags[@]}" -c "$root/runtime/switch/source/lift_audio_diag.c" -o "$tmp/diag.o"
"$cc" "${flags[@]}" -DME1_AUDIO -c "$root/runtime/switch/source/lift_audio_session.c" -o "$tmp/audio-session.o"
"$cc" "${flags[@]}" -DME1_AUDIO -c "$root/runtime/switch/source/lift_session.c" -o "$tmp/session.o"
/opt/devkitpro/devkitA64/bin/aarch64-none-elf-g++ "${flags[@]}" -std=gnu++20 -fno-exceptions -DME1_AUDIO -MD -MP -c "$root/runtime/switch/source/lift_audio3d.cpp" -o "$tmp/audio3d.o"
"$cc" "${flags[@]}" -DME1_AUDIO -c "$root/tests/t55_audio/console_probe.c" -o "$tmp/probe.o"
for obj in "$tmp"/*.o; do
 "$objdump" -d "$obj" > "$obj.dump"
 if grep -Eiq '\b(axflag|xaflag|cntvct_el0|gcspr_el0|tpidr2_el0|tpidr_el0)\b' "$obj.dump"; then echo "forbidden instruction: $obj" >&2; exit 1; fi
done
echo DEVKITA64_AUDIO_ISA_PASS
