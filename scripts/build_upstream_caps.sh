#!/bin/bash
# Diagnostic NRO only. Does not overwrite any existing runtime or FTP candidate.
set -euo pipefail
root=$(cd "$(dirname "$0")/.." && pwd)
out=$(realpath -m "$1");mkdir -p "$out"
source /opt/devkitpro/devkita64.sh
export DEVKITPRO=/opt/devkitpro
cd "$out"
cxx=$DEVKITPRO/devkitA64/bin/aarch64-none-elf-g++
"$cxx" -std=gnu++23 -O2 -g -D__SWITCH__ -ffunction-sections -fdata-sections -mcpu=cortex-a78c+crypto -mtp=soft -fPIE -I$DEVKITPRO/portlibs/switch2/include -I$DEVKITPRO/libounce/include -I$DEVKITPRO/libnx/include -c "$root/renderer/offscreen/ouncevk_capabilities.cpp" -o capabilities.o
"$cxx" -specs=$DEVKITPRO/libnx/switch.specs -mcpu=cortex-a78c+crypto -mtp=soft -fPIE -Wl,-Map,ME1-UPSTREAM-CAPS.map capabilities.o -L$DEVKITPRO/portlibs/switch2/lib -L$DEVKITPRO/libounce/lib -L$DEVKITPRO/libnx/lib -lvulkan -lkaihen -lnx -o ME1-UPSTREAM-CAPS.elf
python3 "$root/scripts/patch_replay_libgcc.py" ME1-UPSTREAM-CAPS.elf ME1-UPSTREAM-CAPS-patched.elf
nacptool --create ME1-UPSTREAM-CAPS me1-sw2 0.1 ME1-UPSTREAM-CAPS.nacp
elf2nro ME1-UPSTREAM-CAPS-patched.elf ME1-UPSTREAM-CAPS.nro --nacp=ME1-UPSTREAM-CAPS.nacp
python3 "$root/scripts/check_nro.py" ME1-UPSTREAM-CAPS.nro ME1-UPSTREAM-CAPS-patched.elf > static.txt
sha256sum ME1-UPSTREAM-CAPS.nro ME1-UPSTREAM-CAPS-patched.elf /opt/devkitpro/portlibs/switch2/lib/libouncevk.a > hashes.txt
