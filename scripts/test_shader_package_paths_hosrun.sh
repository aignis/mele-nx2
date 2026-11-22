#!/bin/bash
# Usage: bash scripts/test_shader_package_paths_hosrun.sh /path/to/corpus.me1spk /path/to/hosrun /path/to/build-output /path/to/requests
set -euo pipefail
root=$(cd "$(dirname "$0")/.." && pwd)
package=$(realpath "$1")
hosrun=$(realpath "$2")
build=$(realpath -m "$3")
requests=$(realpath "$4")
source /opt/devkitpro/devkita64.sh
export DEVKITPRO=/opt/devkitpro
make -C "$root/runtime/switch" -f Makefile.gcnlib -j8
mkdir -p "$build/sdmc/switch"
cd "$build"
cxx=$DEVKITPRO/devkitA64/bin/aarch64-none-elf-g++
"$cxx" -std=gnu++23 -O2 -g -D__SWITCH__ -ffunction-sections -mcpu=cortex-a78c+crypto -mtp=soft -fPIE -I"$DEVKITPRO/libounce/include" -I"$DEVKITPRO/libnx/include" -I"$root/third_party/shadps4_shader/include" -c "$root/runtime/switch/test/test_shader_package_paths.cpp" -o probe.o
"$cxx" -specs="$DEVKITPRO/libnx/switch.specs" -mcpu=cortex-a78c+crypto -mtp=soft -fPIE -Wl,-Map,probe.map probe.o "$root/runtime/switch/build-gcnlib/libgcn_recompiler.a" -L"$DEVKITPRO/portlibs/switch2/lib" -L"$DEVKITPRO/libounce/lib" -L"$DEVKITPRO/libnx/lib" -lkaihen -lnx -o probe.elf
python3 "$root/scripts/patch_replay_libgcc.py" probe.elf probe-patched.elf
nacptool --create ME1-SHADER-PATHS me1-sw2 1.0 probe.nacp
elf2nro probe-patched.elf sdmc/switch/probe.nro --nacp=probe.nacp
mkdir -p sdmc/me1/f22
cp "$package" sdmc/me1/shaders.me1spk
mkdir -p sdmc/requests
: > sdmc/requests.txt
for request in "$requests"/*.me1req; do
    cp "$request" sdmc/requests/
    printf '%s\n' "${request##*/}" >> sdmc/requests.txt
done
true
HOS_LOG_LEVEL=info qemu-aarch64-static -L /usr/aarch64-linux-gnu "$hosrun" --sdmc "$build/sdmc" "$build/sdmc/switch/probe.nro"
cat sdmc/paths.txt
grep -q '^PATHS_PASS ' sdmc/paths.txt
