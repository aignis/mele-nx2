#!/bin/bash
# Git Bash/Windows: real x86-64 versus the patched ARM lifter under system QEMU.
set -euo pipefail
root=$(cd "$(dirname "$0")/.." && pwd)
stage=$(cd "$1" && pwd)
out=$(realpath -m "$2")
clang='/c/Program Files/LLVM/bin/clang.exe'
qemu='/c/Program Files/qemu/qemu-system-aarch64.exe'
mkdir -p "$out"
export GOPROXY=off GOTOOLCHAIN=local
(cd "$stage" && go test ./pkg/lifter && go vet ./pkg/lifter ./cmd/me1-cpu-check && go build -o "$out/generator.exe" ./cmd/lifter-difftest-me1 && go build -o "$out/relift.exe" ./cmd/me1-cpu-check)
python "$root/scripts/prepare_pmulhuw_cases.py" "$out"
"$out/generator.exe" -image "$out/cases.bin" -dis "$out/listing.txt" -out "$out" -max-per-op 100 -packed-high-only
python "$root/tools/difftest/fix_native.py" "$out/native_tests.s" "$out/native_tests_win.s"
"$clang" -O1 -w -DDT_DIRECTED_WORDS -I"$root/tools/difftest" "$root/tools/difftest/native_win.c" "$out/native_tests_win.s" -o "$out/native.exe"
"$out/native.exe" "$out/native.bin"
python "$root/tools/macho_asm_to_elf.py" "$out/asm_tests.s" "$out/asm_tests_elf.s"
"$clang" --target=aarch64-none-elf -march=armv8.5-a -nostdlib -ffreestanding -fno-builtin '-DDT_RESULT_PATH="asm.bin"' -O1 -w -DDT_DIRECTED_WORDS -I"$root/tools/difftest/bare_inc" -I"$root/tools/difftest" -fuse-ld=lld -Wl,-Ttext=0x40080000 -Wl,-e,_start "$root/tools/difftest/asm_bare.c" "$out/asm_tests_elf.s" -o "$out/asm.elf"
cd "$out"
rm -f asm.bin
timeout 180 "$qemu" -M virt -cpu max -m 1024 -nographic -semihosting-config enable=on,target=native -kernel asm.elf
python "$root/tools/difftest/compare.py" native.bin asm.bin tests.txt --real-x86 --summary summary.md > compare.txt
tail -1 compare.txt
python "$root/scripts/verify_pmulhuw_results.py" "$out"
"$out/relift.exe" "$3" "$4" "$out/relift"
python "$root/tools/macho_asm_to_elf.py" "$out/relift/code_012.s" "$out/relift/code_012_elf.s"
python "$root/scripts/prepare_cpu_chunk.py" "$out/relift/code_012_elf.s" "$out/relift-a78c/code_012.s"
"$clang" --target=aarch64-none-elf -march=armv8.5-a -c "$out/relift-a78c/code_012.s" -o "$out/relift-a78c/code_012.o"
python "$root/scripts/audit_lift_isa.py" "$out/relift-a78c" "$out/relift-a78c/isa.txt"
grep -q 'CONCLUSION: no further unsupported' "$out/relift-a78c/isa.txt"
'/c/Program Files/LLVM/bin/llvm-nm.exe' -u "$out/relift-a78c/code_012.o" > "$out/relift-a78c/undefined.txt"
if grep -q _recomp_unsupported_instruction "$out/relift-a78c/undefined.txt"; then
    echo 'RELIFT_OBJECT_FAIL unsupported remains'; exit 1
fi
echo 'RELIFT_OBJECT_PASS unsupported_references=0'
