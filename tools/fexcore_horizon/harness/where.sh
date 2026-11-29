#!/bin/bash
# Which function contains the given ELF text offsets? usage: where.sh 0x19f298 0x1a139c ...
# (addr2line cannot read clang's -g1 DWARF with this binutils, so use the symbol table.)
. "$(dirname "${BASH_SOURCE[0]}")/../common.sh"
ELF="$OUT/fexcore-harness.elf"
"$A64/bin/aarch64-none-elf-nm" -n -C "$ELF" 2>/dev/null | grep -E ' [tTwW] ' > "$OUT/syms.txt"
for a in "$@"; do
  echo "== $a"
  awk -v A=$((a)) 'BEGIN{best=""} { v=strtonum("0x"$1); if (v<=A) best=$0; else {print best; exit} }' "$OUT/syms.txt"
  "$A64/bin/aarch64-none-elf-objdump" -d --start-address=$((a-8)) --stop-address=$((a+8)) "$ELF" 2>/dev/null | tail -4
done
