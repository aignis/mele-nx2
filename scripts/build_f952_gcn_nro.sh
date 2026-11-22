#!/bin/bash
set -euo pipefail
root=$(cd "$(dirname "$0")/.." && pwd)
out=$(realpath -m "$1")
source_dir=$(realpath "$2");domain=$(realpath "$3");pc_build=$(realpath "$4");compiled=$(realpath "$5")
resource_file=$(realpath "${6:-$compiled/gcn-resources.bin}")
bash "$root/scripts/build_nonsparse_bda_nro.sh" "$out" "$source_dir" "$domain" "$pc_build" "$root/renderer/offscreen/f952_gcn_gpu.cpp" ME1-GCN-F952
cp "$compiled/gcn-original.spv" "$out/ME1-GCN-F952.spv"
cp "$resource_file" "$out/ME1-GCN-F952-resources.bin"
cd "$out"
sha256sum ME1-GCN-F952.nro ME1-GCN-F952-patched.elf ME1-GCN-F952.spv ME1-GCN-F952-resources.bin /opt/devkitpro/portlibs/switch2/lib/libouncevk.a > package-hashes.txt
