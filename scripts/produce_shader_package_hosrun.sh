#!/bin/bash
# Rebuild the Switch producer from this checkout. Never accept hosrun exit alone.
set -euo pipefail
root=$(cd "$(dirname "$0")/.." && pwd)
requests=$(realpath "$1"); hosrun=$(realpath "$2"); build=$(realpath -m "$3")
source /opt/devkitpro/devkita64.sh
export DEVKITPRO=/opt/devkitpro
make -C "$root/runtime/switch" -f Makefile.gcnlib -j8
mkdir -p "$build/sdmc/requests" "$build/sdmc/switch"
cp "$requests"/*.me1req "$build/sdmc/requests/"
find "$requests" -maxdepth 1 -name '*.me1req' -printf '%f\n' | sort > "$build/sdmc/requests.txt"
count=$(wc -l < "$build/sdmc/requests.txt")
cd "$build"
cxx=$DEVKITPRO/devkitA64/bin/aarch64-none-elf-g++
"$cxx" -std=gnu++23 -O2 -g -D__SWITCH__ -DLIFT_NOLOG -ffunction-sections -mcpu=cortex-a78c+crypto -mtp=soft -fPIE -I"$DEVKITPRO/libounce/include" -I"$DEVKITPRO/libnx/include" -I"$root/third_party/shadps4_shader/include" -c "$root/runtime/switch/test/produce_shader_package.cpp" -o probe.o
"$cxx" -specs="$DEVKITPRO/libnx/switch.specs" -mcpu=cortex-a78c+crypto -mtp=soft -fPIE -Wl,-Map,probe.map probe.o "$root/runtime/switch/build-gcnlib/libgcn_recompiler.a" -L"$DEVKITPRO/portlibs/switch2/lib" -L"$DEVKITPRO/libounce/lib" -L"$DEVKITPRO/libnx/lib" -lkaihen -lnx -o probe.elf
python3 "$root/scripts/patch_replay_libgcc.py" probe.elf probe-patched.elf
nacptool --create ME1-SHADER-CORPUS me1-sw2 1.0 probe.nacp
elf2nro probe-patched.elf sdmc/switch/probe.nro --nacp=probe.nacp
python3 "$root/scripts/check_nro.py" sdmc/switch/probe.nro probe-patched.elf > static.txt
rm -f sdmc/producer.txt
HOS_LOG_LEVEL=info qemu-aarch64-static -L /usr/aarch64-linux-gnu "$hosrun" --sdmc "$build/sdmc" "$build/sdmc/switch/probe.nro"
! grep -q '^NATIVE_PACKAGE_FAIL' sdmc/producer.txt
grep -E "^NATIVE_PACKAGE_PASS .*contract=.*f5.* generation_compiles=$count verification_compiles=0 requests=$count$" sdmc/producer.txt
test "$(grep -c '^NATIVE_GENERATED ' sdmc/producer.txt)" -eq "$count"
test "$(grep -c '^NATIVE_RESOLVED ' sdmc/producer.txt)" -eq "$count"
