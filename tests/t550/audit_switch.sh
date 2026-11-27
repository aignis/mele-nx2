#!/bin/bash
set -euo pipefail
root=$(cd "$(dirname "$0")/../.." && pwd)
# Reuse the generated corpus import-map header, without generating/linking an NRO.
import_dir=${1:?Usage: audit_switch.sh DIRECTORY_CONTAINING_import_map.h OUTPUT_DIRECTORY}
out=${2:?Supply an isolated ext4 output directory}
test -f "$import_dir/import_map.h"
mkdir -p "$out"
cc=/opt/devkitpro/devkitA64/bin/aarch64-none-elf-gcc
flags=(-O2 -Wall -Wextra -Werror -mcpu=cortex-a78c+crypto -mtp=soft -fPIE -fshort-wchar -D__SWITCH__ -DME1_AUDIO -I/opt/devkitpro/libounce/include -I/opt/devkitpro/libnx/include -I"$root/runtime/switch/source" -I"$root/runtime/bare" -I"$import_dir")
for unit in lift_audio_diag lift_hle_io lift_dispatch lift_audio_sw2 lift_audio_session; do
 "$cc" "${flags[@]}" -MD -MF "$out/$unit.d" -c "$root/runtime/switch/source/$unit.c" -o "$out/$unit.o"
done
echo T550_SWITCH_ALL_DIAGNOSTIC_HEADER_USERS_PASS
