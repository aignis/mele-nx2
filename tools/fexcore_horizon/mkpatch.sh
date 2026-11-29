#!/bin/bash
# Export the Horizon port as one patch against the pinned FEX base:
#   patches/fexcore-horizon.patch   (apply with: patch -p1 in the FEX root; fetch.sh does it)
# Source of truth while developing: the work tree (FEX_WORK, edited in place). The pristine side is the clone at the base SHA.
set -euo pipefail
HZ_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
P="${1:-/home/icasula/e3-t1001/fex-macos}"                                         # pristine checkout at the base SHA
W="${2:-/mnt/c/Users/halco/AppData/Local/RelevoHost/data/fexwork}"                 # work tree
T="$(mktemp -d)"
trap 'rm -rf "$T"' EXIT
mkdir -p "$T/a" "$T/b"
for d in FEXCore FEXHeaderUtils CodeEmitter; do
  rsync -a "$P/$d/" "$T/a/$d/"
  rsync -a "$W/$d/" "$T/b/$d/"
done
rsync -a "$W/Horizon/" "$T/b/Horizon/"
mkdir -p "$HZ_DIR/patches"
( cd "$T" && diff -ruN a b || true ) | sed -e 's/\r$//' > "$HZ_DIR/patches/fexcore-horizon.patch"
echo "patch: $(wc -l < "$HZ_DIR/patches/fexcore-horizon.patch") lines, $(grep -c '^diff ' "$HZ_DIR/patches/fexcore-horizon.patch") files, sha256=$(sha256sum "$HZ_DIR/patches/fexcore-horizon.patch" | cut -c1-16)"
grep '^diff ' "$HZ_DIR/patches/fexcore-horizon.patch" | sed 's|^diff -ruN a/||; s| b/.*||'
