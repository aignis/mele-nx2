#!/bin/bash
# Compose the verified T1038 package without rebuilding the delivered library.
set -euo pipefail
PKG=$(realpath "${1:?package directory}")
export OUT=$(realpath -m "${2:?external output directory}")
H=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
(cd "$PKG" && sha256sum --quiet -c SHA256SUMS)
export FEX_SRC="$PKG/src/fex"
mkdir -p "$OUT/gen"
cp -a "$PKG/include/generated/include" "$OUT/gen/"
cp -a "$PKG/include/generated/generated" "$OUT/gen/"
cp "$PKG/lib/libfexcore_horizon.a" "$OUT/"
bash "$H/build_harness.sh" --nro
