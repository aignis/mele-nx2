#!/bin/bash
# Normal memory and the actual staged GuestContext header, under AArch64 Linux.
set -euo pipefail
root=$(cd "$(dirname "$0")/.." && pwd)
stage=$(realpath "$1")
out=$(realpath "$2")
aarch64-linux-gnu-gcc -std=gnu11 -O1 -static -I"$stage" "$root/tools/difftest/mmx/emitted_linux.c" "$out/emitted.s" -o "$out/emitted-linux"
sha256sum "$out/emitted-linux" > "$out/linux-before.sha256"
qemu-aarch64-static "$out/emitted-linux" > "$out/linux.txt"
sha256sum "$out/emitted-linux" > "$out/linux-after.sha256"
cmp "$out/linux-before.sha256" "$out/linux-after.sha256"
