#!/bin/bash
# Original code_012.o and the exact callback/shim objects from a complete runtime build.
set -euo pipefail
root=$(cd "$(dirname "$0")/.." && pwd)
stage=$(realpath "$1");hosrun=$(realpath "$2");image=$(realpath "$3")
runtime_build="$root/runtime/switch/build-${4:-ME1-CPU-M1}"
test -f "$runtime_build/sw_trampoline.o"
test -f "$runtime_build/bare_guest_call.o"
source /opt/devkitpro/devkita64.sh
export DEVKITPRO=/opt/devkitpro
functional="$stage/${CPU_CHUNK_FUNCTIONAL_DIR:-functional-final}"
out="$stage/${CPU_CHUNK_HOSRUN_DIR:-functional-hosrun}";mkdir -p "$out/sdmc/switch"
cc=$DEVKITPRO/devkitA64/bin/aarch64-none-elf-gcc
flags=(-O2 -g -D__SWITCH__ -DLIFT_NOLOG -mcpu=cortex-a78c+crypto -mtp=soft -fPIE -I$DEVKITPRO/libounce/include -I$DEVKITPRO/libnx/include)
"$cc" "${flags[@]}" -c "$root/tools/difftest/chunk/whole_function.c" -o "$out/harness.o"
"$cc" "${flags[@]}" -c "$root/tools/difftest/chunk/callback_probe.S" -o "$out/probe.o"
"$cc" "${flags[@]}" -c "$functional/unexecuted_dependencies.S" -o "$out/dependencies.o"
"$cc" -specs="$DEVKITPRO/libnx/switch.specs" -mcpu=cortex-a78c+crypto -mtp=soft -fPIE "$stage/corpus/code_012.o" "$runtime_build/sw_trampoline.o" "$runtime_build/bare_guest_call.o" "$out/harness.o" "$out/probe.o" "$out/dependencies.o" ${CPU_CHUNK_HOST_CONTEXT_OBJECTS:-} -L$DEVKITPRO/portlibs/switch2/lib -L$DEVKITPRO/libounce/lib -L$DEVKITPRO/libnx/lib -lkaihen -lnx -o "$out/probe.elf"
$DEVKITPRO/devkitA64/bin/aarch64-none-elf-nm "$out/probe.elf" > "$out/symbols.txt"
if grep -q ' __arm_tpidr2_save$' "$out/symbols.txt";then
 python3 "$root/scripts/patch_replay_libgcc.py" "$out/probe.elf" "$out/probe-patched.elf"
else cp "$out/probe.elf" "$out/probe-patched.elf";fi
nacptool --create ME1-CPU-CHUNK me1-sw2 1.0 "$out/probe.nacp"
elf2nro "$out/probe-patched.elf" "$out/sdmc/switch/ME1-CPU-CHUNK.nro" --nacp="$out/probe.nacp"
python3 "$root/scripts/check_nro.py" "$out/sdmc/switch/ME1-CPU-CHUNK.nro" "$out/probe-patched.elf" > "$out/static.txt"
cp "$image" "$out/sdmc/guest_image.bin"
HOS_LOG_LEVEL=info qemu-aarch64-static -L /usr/aarch64-linux-gnu "$hosrun" --sdmc "$out/sdmc" "$out/sdmc/switch/ME1-CPU-CHUNK.nro"
grep -q '^RUNTIME_CALLBACK_SHIM_PASS ' "$out/sdmc/cpu-chunk.txt"
grep -q '^WHOLE_FUNCTION_EXECUTED cases=32 ' "$out/sdmc/cpu-chunk.txt"
cmp "$functional/native.bin" "$out/sdmc/arm.bin"
echo CPU_CHUNK_HOSRUN_PASS cases=32 actual_runtime_objects=1 native_bytes_match=1
