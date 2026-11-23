#!/bin/bash
set -euo pipefail
root=$(cd "$(dirname "$0")/../.." && pwd)
out=${1:?output directory required}
mkdir -p "$out"
export DEVKITPRO=/opt/devkitpro
source "$DEVKITPRO/devkita64.sh"
cc=$DEVKITPRO/devkitA64/bin/aarch64-none-elf-gcc
"$cc" -std=gnu11 -D__SWITCH__ -D__SWITCH2__ -O2 -g -mcpu=cortex-a78c+crypto -mtp=soft -fPIE -ffunction-sections -I"$DEVKITPRO/libounce/include" -I"$DEVKITPRO/libnx/include" -I"$DEVKITPRO/portlibs/switch2/include" -c "$root/tests/e2_t4/vulkan_heaps.c" -o "$out/probe.o"
"$cc" -specs="$DEVKITPRO/libounce/switch.specs" -mcpu=cortex-a78c+crypto -mtp=soft -fPIE -Wl,-Map,"$out/probe.map" "$out/probe.o" -L"$DEVKITPRO/portlibs/switch2/lib" -L"$DEVKITPRO/libounce/lib" -L"$DEVKITPRO/libnx/lib" -lvulkan -lkaihen -lnx -o "$out/probe.elf"
nacptool --create "ME1 T4 heaps" "ME1" 1.0.0 "$out/probe.nacp"
elf2nro "$out/probe.elf" "$out/e2-t4-vulkan-heaps.nro" --nacp="$out/probe.nacp"
python3 "$root/scripts/check_nro.py" "$out/e2-t4-vulkan-heaps.nro" "$out/probe.elf" | tee "$out/check.log"
sha256sum "$out/e2-t4-vulkan-heaps.nro"
