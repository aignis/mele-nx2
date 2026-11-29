#!/bin/bash
# Reproduce the FEXCore-for-Horizon source tree from scratch (WSL/Linux):
#   1. clone the macOS FEX fork at the pinned base SHA (FEXCore + submodules fmt, xxhash, unordered_dense)
#   2. apply patches/fexcore-horizon.patch
# Result: $FEX_SRC, ready for build.sh. Base: ke7in-zz/FEX @ 957754da7c8a80cc77b1956b62fc957a25664d23 (CPUID commit,
# 2026-11-26). FEX is MIT licensed; this tree is built locally and is not a contribution upstream (FEX's AGENTS.md
# forbids AI-generated upstream contributions).
set -euo pipefail
HZ_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
FEX_SRC="${FEX_SRC:-/home/icasula/e3-t1001/src}"
BASE_SHA=957754da7c8a80cc77b1956b62fc957a25664d23
REPO="${FEX_REPO:-https://github.com/ke7in-zz/FEX.git}"
if [ -e "$FEX_SRC/.hz-fetched" ]; then echo "already fetched: $FEX_SRC"; exit 0; fi
rm -rf "$FEX_SRC.tmp"
git clone --filter=blob:none --no-checkout "$REPO" "$FEX_SRC.tmp"
git -C "$FEX_SRC.tmp" fetch origin "$BASE_SHA"
git -C "$FEX_SRC.tmp" checkout -q "$BASE_SHA"
git -C "$FEX_SRC.tmp" submodule update --init --depth 1 --filter=blob:none External/fmt External/xxhash External/unordered_dense
( cd "$FEX_SRC.tmp" && patch -p1 --no-backup-if-mismatch < "$HZ_DIR/patches/fexcore-horizon.patch" )
echo "$BASE_SHA" > "$FEX_SRC.tmp/.hz-fetched"
rm -rf "$FEX_SRC"
mv "$FEX_SRC.tmp" "$FEX_SRC"
echo "fetched $FEX_SRC at $BASE_SHA + patch"
