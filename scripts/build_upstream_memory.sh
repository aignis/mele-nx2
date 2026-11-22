#!/bin/bash
# Diagnostic NRO only. Does not overwrite any existing runtime or FTP candidate.
set -euo pipefail
root=$(cd "$(dirname "$0")/.." && pwd)
out=$(realpath -m "$1");mkdir -p "$out"
source /opt/devkitpro/devkita64.sh
export DEVKITPRO=/opt/devkitpro
cd "$out"
cxx=$DEVKITPRO/devkitA64/bin/aarch64-none-elf-g++
"$cxx" -std=gnu++23 -O2 -g -D__SWITCH__ -ffunction-sections -fdata-sections -mcpu=cortex-a78c+crypto -mtp=soft -fPIE -I$DEVKITPRO/portlibs/switch2/include -I$DEVKITPRO/libounce/include -I$DEVKITPRO/libnx/include -c "$root/tests/upstream/guest_memory.cpp" -o memory.o
"$cxx" -specs=$DEVKITPRO/libnx/switch.specs -mcpu=cortex-a78c+crypto -mtp=soft -fPIE -Wl,-Map,ME1-UPSTREAM-MEMORY.map memory.o -L$DEVKITPRO/portlibs/switch2/lib -L$DEVKITPRO/libounce/lib -L$DEVKITPRO/libnx/lib -lkaihen -lnx -o ME1-UPSTREAM-MEMORY.elf
python3 "$root/scripts/patch_replay_libgcc.py" ME1-UPSTREAM-MEMORY.elf ME1-UPSTREAM-MEMORY-patched.elf
nacptool --create ME1-UPSTREAM-MEMORY me1-sw2 0.1 ME1-UPSTREAM-MEMORY.nacp
elf2nro ME1-UPSTREAM-MEMORY-patched.elf ME1-UPSTREAM-MEMORY.nro --nacp=ME1-UPSTREAM-MEMORY.nacp
python3 "$root/scripts/check_nro.py" ME1-UPSTREAM-MEMORY.nro ME1-UPSTREAM-MEMORY-patched.elf > static.txt
sha256sum ME1-UPSTREAM-MEMORY.nro ME1-UPSTREAM-MEMORY-patched.elf > hashes.txt
