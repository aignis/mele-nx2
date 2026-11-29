#!/bin/bash
# Copy the subset of the pristine FEX checkout that the Horizon port edits/reads into a work tree (Windows-side, so it
# can be edited with ordinary tools), excluding .git. Re-running does not overwrite existing files.
set -euo pipefail
P="${1:-/home/icasula/e3-t1001/fex-macos}"
W="${2:-/mnt/c/Users/halco/AppData/Local/RelevoHost/data/fexwork}"
mkdir -p "$W"
cd "$P"
for d in FEXCore FEXHeaderUtils CodeEmitter External/cephes External/SoftFloat-3e; do
  mkdir -p "$W/$d"
  rsync -a --ignore-existing "$d/" "$W/$d/"
done
mkdir -p "$W/External/xxhash" "$W/External/fmt" "$W/External/unordered_dense"
cp -n External/xxhash/xxhash.h External/xxhash/xxhash.c "$W/External/xxhash/"
rsync -a --ignore-existing External/fmt/include External/fmt/src "$W/External/fmt/"
rsync -a --ignore-existing External/unordered_dense/include "$W/External/unordered_dense/"
mkdir -p "$W/Source/Tools/CommonTools" "$W/Source/Tools/TestHarnessRunner" "$W/unittests/ASM"
cp -n Source/Tools/CommonTools/HarnessHelpers.h "$W/Source/Tools/CommonTools/"
cp -n Source/Tools/TestHarnessRunner/TestHarnessRunner.cpp "$W/Source/Tools/TestHarnessRunner/"
cp -n unittests/ASM/mov.asm "$W/unittests/ASM/"
cp -n LICENSE "$W/"
du -sh "$W"
