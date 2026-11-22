#!/bin/bash
# Reuses the actual Makefile-generated Switch trampoline and production CPU helpers.
set -euo pipefail
root=$(cd "$(dirname "$0")/.." && pwd)
hosrun=$(realpath "$1")
build=$(realpath -m "$2")
source /opt/devkitpro/devkita64.sh
export DEVKITPRO=/opt/devkitpro
mkdir -p "$build"
# Build the same generated source rule as the runtime; no full-corpus link needed.
make -C "$build" -f "$root/runtime/switch/Makefile.runtime-lift" BUILD="$(basename "$build")" TOPDIR="$root/runtime/switch" ROOT="$root" sw_trampoline.S
python3 "$root/scripts/prepare_cpu_fault_probe.py" "$build/sw_trampoline.S" "$build"
cd "$build"
cc=$DEVKITPRO/devkitA64/bin/aarch64-none-elf-gcc
flags=(-O2 -g -D__SWITCH__ -DLIFT_NOLOG -mcpu=cortex-a78c+crypto -mtp=soft -fPIE -I"$DEVKITPRO/libounce/include" -I"$DEVKITPRO/libnx/include" -I"$root/runtime/switch/source")
"$cc" "${flags[@]}" -c "$root/runtime/switch/source/lift_cpu_fault.c" -o fault.o
"$cc" "${flags[@]}" -c "$root/runtime/switch/source/lift_dispatch_support.S" -o bridge.o
"$cc" "${flags[@]}" -c "$root/runtime/switch/test/test_cpu_fault.c" -o probe.o
"$cc" "${flags[@]}" -c helpers.S -o helpers.o
"$cc" "${flags[@]}" -c pause-state.S -o pause.o
"$cc" "${flags[@]}" -specs="$DEVKITPRO/libnx/switch.specs" fault.o bridge.o helpers.o pause.o probe.o -L"$DEVKITPRO/portlibs/switch2/lib" -L"$DEVKITPRO/libounce/lib" -L"$DEVKITPRO/libnx/lib" -lkaihen -lnx -o probe.elf
# This C-only probe links no libgcc unwinder/SME helpers. Apply the guarded
# replay patch only when those helpers are actually present.
"$DEVKITPRO/devkitA64/bin/aarch64-none-elf-nm" probe.elf > probe-symbols.txt
if grep -q ' __arm_tpidr2_save$' probe-symbols.txt; then
    python3 "$root/scripts/patch_replay_libgcc.py" probe.elf probe-patched.elf
else
    cp probe.elf probe-patched.elf
fi
nacptool --create ME1-CPU-FAIL me1-sw2 1.0 probe.nacp
elf2nro probe-patched.elf probe.nro --nacp=probe.nacp
python3 "$root/scripts/check_nro.py" probe.nro probe.elf > static.txt
for mode in u h; do
    mkdir -p "$mode/switch"
    cp probe.nro "$mode/switch/probe.nro"
    printf '%s' "$mode" > "$mode/mode.txt"
    rm -f "$mode/RETURNED-FAIL.txt" "$mode/incident.txt" "$mode/before.txt" "$mode/cpu-fault.bin"
    HOS_LOG_LEVEL=info qemu-aarch64-static -L /usr/aarch64-linux-gnu "$hosrun" --sdmc "$build/$mode" "$build/$mode/switch/probe.nro"
    cat "$mode/before.txt" "$mode/incident.txt"
    test ! -e "$mode/RETURNED-FAIL.txt"
    grep -q '^PAUSE_PASS ' "$mode/before.txt"
    grep -q '^CPU_FAULT_RAM_PASS DIAG=0 ' "$mode/incident.txt"
done
python3 - <<'PY'
import pathlib, struct
for mode, kind, site, fn, helper, msg in [
    ('u', 1, 0x123456789abcdef0, 0x1122334455667788, b'_recomp_unsupported_instruction', b'directed unsupported instruction'),
    ('h', 2, 0, 0, b'_recomp_vaeskeygenassist', b'runtime helper is not implemented')]:
    b = pathlib.Path(mode, 'cpu-fault.bin').read_bytes()
    assert len(b) == 392
    version, actual, s, f, host, ht, mt = struct.unpack_from('<IIQQQII', b)
    assert (version, actual, s, f, ht, mt) == (1, kind, site, fn, 0, 0)
    assert host != 0 and b[40:136].split(b'\0')[0] == helper and b[136:].split(b'\0')[0] == msg
print('CPU_FAULT_HOSRUN_PASS cases=2 RAM=392 DIAG=0 no_return=2 pause_full_state=2')
PY
