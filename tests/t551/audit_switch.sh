#!/bin/bash
set -euo pipefail
root=$(cd "$(dirname "$0")/../.." && pwd)
import_dir=${1:?Usage: audit_switch.sh IMPORT_MAP_DIRECTORY OUTPUT_DIRECTORY}
out=${2:?Supply isolated output directory}
# Keep T550's complete diagnostic-header dependency audit.
bash "$root/tests/t550/audit_switch.sh" "$import_dir" "$out"
cc=/opt/devkitpro/devkitA64/bin/aarch64-none-elf-gcc
flags=(-O2 -Wall -Wextra -Werror -mcpu=cortex-a78c+crypto -mtp=soft -fPIE -fshort-wchar -D__SWITCH__ -DME1_AUDIO -DLIFT_GFX=1 -DLIFT_VIDEOCORE -DLIFT_TRACE_RING=1 -DLIFT_NATIVE_2CORE -DLIFT_SYNC_CHECKS -I/opt/devkitpro/libounce/include -I/opt/devkitpro/libnx/include -I"$root/runtime/switch/source" -I"$root/runtime/bare" -I"$import_dir")
for unit in lift_rumble lift_rumble_hid runtime_lift lift_hle_io lift_dispatch; do
 "$cc" "${flags[@]}" -MD -MF "$out/$unit.d" -c "$root/runtime/switch/source/$unit.c" -o "$out/$unit.o"
done
# Preserve a combined relocatable bridge (not an executable/NRO) for symbol audit.
"$cc" -nostdlib -r "$out/lift_rumble.o" "$out/lift_rumble_hid.o" -o "$out/rumble-combined.o"
if /opt/devkitpro/devkitA64/bin/aarch64-none-elf-nm -u "$out/rumble-combined.o" | grep -E '__atomic|lift_rumble_'; then
 echo 'Unresolved rumble mailbox or atomic support symbol' >&2; exit 1
fi
echo T551_SWITCH_ALL_DEPENDENTS_PASS
