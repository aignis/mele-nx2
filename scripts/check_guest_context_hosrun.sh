#!/bin/bash
set -euo pipefail
root=$(cd "$(dirname "$0")/.." && pwd)
stage=$(realpath -m "$1");hosrun=$(realpath "$2")
mkdir -p "$stage"
source /opt/devkitpro/devkita64.sh
export DEVKITPRO=/opt/devkitpro
target=${GUEST_CONTEXT_TARGET:-ME1-PFOF-ABI}
build="$root/runtime/switch/build-$target"
mkdir -p "$build"
make -B -C "$build" -f "$root/runtime/switch/Makefile.runtime-lift" TOPDIR="$root/runtime/switch" DEPSDIR="$build" GFX=1 GFX_TARGET="$target" NORING=1 DEFINES=-DLIFT_NOLOG bare_guest_context.o bare_guest_context_asm.o lift_threads.o sw_threads_asm.o sw_trampoline.o bare_guest_call.o bare_dispatch_guest.o lift_dispatch_support.o lift_cpu_fault.o
target=${GUEST_CONTEXT_TARGET:-ME1-PFOF-ABI}
build="$root/runtime/switch/build-$target"
out="$stage/switch-abi";test ! -e "$out";mkdir -p "$out/sdmc/switch"
cc=$DEVKITPRO/devkitA64/bin/aarch64-none-elf-gcc
flags=(-O2 -g -D__SWITCH__ -DLIFT_NOLOG -mcpu=cortex-a78c+crypto -mtp=soft -fPIE -I$DEVKITPRO/libounce/include -I$DEVKITPRO/libnx/include -I$root/runtime/bare)
extra=()
if test -n "${GUEST_CONTEXT_EMITTED:-}";then
 flags+=(-DLIFT_EMITTED_CONTEXT_GATE)
 "$cc" "${flags[@]}" -c "$GUEST_CONTEXT_EMITTED" -o "$out/emitted.o"
 extra+=("$out/emitted.o")
fi
"$cc" "${flags[@]}" -c "$root/runtime/switch/test/test_guest_context.c" -o "$out/probe.o"
"$cc" "${flags[@]}" -c "$root/runtime/switch/test/guest_context_probe.S" -o "$out/probe_asm.o"
objects=(bare_guest_context bare_guest_context_asm lift_threads sw_threads_asm sw_trampoline bare_guest_call bare_dispatch_guest lift_dispatch_support lift_cpu_fault)
mkdir -p "$out/objects"
args=();for object in "${objects[@]}";do cp "$build/$object.o" "$out/objects/";args+=("$out/objects/$object.o");done
"$cc" -specs=$DEVKITPRO/libnx/switch.specs "${flags[@]}" -Wl,-Map,"$out/probe.map" "$out/probe.o" "$out/probe_asm.o" "${args[@]}" "${extra[@]}" -L$DEVKITPRO/libounce/lib -L$DEVKITPRO/libnx/lib -L$DEVKITPRO/portlibs/switch2/lib -lkaihen -lnx -o "$out/probe.elf"
$DEVKITPRO/devkitA64/bin/aarch64-none-elf-nm "$out/probe.elf" > "$out/symbols.txt"
if grep -q ' __arm_tpidr2_save$' "$out/symbols.txt";then
 python3 "$root/scripts/patch_replay_libgcc.py" "$out/probe.elf" "$out/probe-patched.elf"
else cp "$out/probe.elf" "$out/probe-patched.elf";fi
nacptool --create ME1-PFOF-ABI me1-sw2 1.0 "$out/probe.nacp"
elf2nro "$out/probe-patched.elf" "$out/sdmc/switch/ME1-PFOF-ABI.nro" --nacp="$out/probe.nacp"
python3 "$root/scripts/check_nro.py" "$out/sdmc/switch/ME1-PFOF-ABI.nro" "$out/probe-patched.elf" > "$out/static.txt"
sha256sum "$out/sdmc/switch/ME1-PFOF-ABI.nro" > "$out/nro-before.sha256"
HOS_LOG_LEVEL=info timeout 45 qemu-aarch64-static -L /usr/aarch64-linux-gnu "$hosrun" --sdmc "$out/sdmc" "$out/sdmc/switch/ME1-PFOF-ABI.nro"
sha256sum "$out/sdmc/switch/ME1-PFOF-ABI.nro" > "$out/nro-after.sha256"
cmp "$out/nro-before.sha256" "$out/nro-after.sha256"
grep '^GUEST_CONTEXT_ABI errors=0 .*callbacks=12 dispatches=24 HLE=24 external=12 reuse=1$'  "$out/sdmc/guest-context-result.txt"
if test -n "${GUEST_CONTEXT_EMITTED:-}";then
 grep '^EMITTED_CONTEXT_GATE errors=0 ' "$out/sdmc/guest-context-result.txt"
fi
test -f "$out/sdmc/guest-context-errors.txt"
test ! -s "$out/sdmc/guest-context-errors.txt"
echo SWITCH_HOST_CONTEXT_ABI_PASS actual_objects=9 pthread_case=PC_only
