#!/bin/bash
# Parallel version of scripts/assemble-lift.ps1 (P-D38): convert Mach-O -> ELF and assemble every
# lifted chunk that has no .o yet, JOBS at a time (default: number of CPUs).
#   bash scripts/assemble-lift-parallel.sh [JOBS]
cd "$(dirname "$0")/.."
JOBS=${1:-$(nproc)}
CLANG="/c/Program Files/LLVM/bin/clang.exe"
export CLANG
mkdir -p out/lift-elf
one() {
  b=$(basename "$1" .s)
  [ -f "out/lift-elf/$b.o" ] && exit 0
  [ -f "out/lift-elf/$b.s" ] || python tools/macho_asm_to_elf.py "$1" "out/lift-elf/$b.s.tmp" > /dev/null && mv "out/lift-elf/$b.s.tmp" "out/lift-elf/$b.s" 2>/dev/null
  "$CLANG" --target=aarch64-none-elf -march=armv8.5-a -c "out/lift-elf/$b.s" -o "out/lift-elf/$b.o.tmp" \
    && mv "out/lift-elf/$b.o.tmp" "out/lift-elf/$b.o" || echo "FAIL $b"
}
export -f one
ls out/lift/code_*.s | xargs -P "$JOBS" -I{} bash -c 'one {}'
echo "objetos: $(ls out/lift-elf/*.o | wc -l) / $(ls out/lift/code_*.s | wc -l)"
