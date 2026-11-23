#!/bin/bash
set -euo pipefail
root=$(cd "$(dirname "$0")/../.." && pwd)
bench=${1:?tier2 bench directory required}
bench=$(cd "$bench" && pwd)
out="$bench/switch-units"; mkdir -p "$out" "$bench/scratch"; export TMPDIR="$bench/scratch"
cc=/opt/devkitpro/devkitA64/bin/aarch64-none-elf-gcc
objdump=/opt/devkitpro/devkitA64/bin/aarch64-none-elf-objdump
arch=(-mcpu=cortex-a78c+crypto -mtp=soft -fPIE)
inc=(-I/opt/devkitpro/libnx/include -I/opt/devkitpro/libounce/include -I/opt/devkitpro/portlibs/switch2/include -I"$root/runtime/switch/source" -I"$root/runtime/bare" -I"$bench/artifacts/out/lift-gen" -I"$bench/artifacts/out/codex-imports/final")
for name in lift_fast_libc lift_heap lift_dispatch; do
 "$cc" -std=gnu11 -O2 "${arch[@]}" -D__SWITCH__ "${inc[@]}" -c "$root/runtime/switch/source/$name.c" -o "$out/$name.o"
done
sed -e '1s/^\xEF\xBB\xBF//' -e 's/\r$//' "$root/runtime/bare/trampoline.S" | python3 "$root/scripts/gen_fast_trampoline.py" > "$out/sw_trampoline.S"
"$cc" "${arch[@]}" -D__SWITCH__ "${inc[@]}" -c "$out/sw_trampoline.S" -o "$out/sw_trampoline.o"
"$objdump" -d "$out"/*.o > "$out/disassembly.txt"
if grep -E -i '\b(cntvct_el0|axflag|xaflag|gcspr_el0|tpidr2_el0)\b' "$out/disassembly.txt"; then echo FORBIDDEN_ISA; exit 1; fi
python3 "$root/tests/e2_t7d/check_sysregs.py" "$out/disassembly.txt"
grep -i cntpct_el0 "$out/disassembly.txt" >/dev/null
echo SWITCH_TIER2_OBJECTS_PASS
