#!/bin/bash
# Reproducibility check: build the library, harness ELF and NRO twice from different source/output/script locations and
# compare SHA256 of libfexcore_horizon.a, fexcore-harness.elf and probe-fexcore-mov-segments.nro. Different hashes would mean a build
# location leaks into the output (compare_builds.py then shows which loadable segments differ and why).
#   usage: repro_check.sh [workdir]      (default /home/icasula/e3-t1001/repro)
set -euo pipefail
D="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
W="${1:-/home/icasula/e3-t1001/repro}"
mkdir -p "$W"
W=$(mktemp -d "$W/run.XXXXXXXX")
echo "Reproducibility outputs: $W"
export RECEIPT_COMMIT="${RECEIPT_COMMIT:-$(git -C "$D" rev-parse HEAD)}"
export RECEIPT_DIRTY="${RECEIPT_DIRTY:-$(git -C "$D" status --porcelain -- . | wc -l)}"
mkdir "$W/a" "$W/b"
cp -r "$D" "$W/b/hz"                       # second copy of the scripts: different script location too
for v in a b; do
  if [ "$v" = a ]; then HZ="$D"; else HZ="$W/b/hz"; fi
  FEX_SRC="$W/$v/src" OUT="$W/$v/out" bash "$HZ/fetch.sh" > "$W/$v.fetch.log" 2>&1
  FEX_SRC="$W/$v/src" OUT="$W/$v/out" bash "$HZ/build.sh" > "$W/$v.build.log" 2>&1
  FEX_SRC="$W/$v/src" OUT="$W/$v/out" bash "$HZ/harness/build_harness.sh" --nro > "$W/$v.harness.log" 2>&1
  FEX_SRC="$W/$v/src" OUT="$W/$v/out" bash "$HZ/package.sh" > "$W/$v.package.log" 2>&1
done
for f in libfexcore_horizon.a fexcore-harness.elf probe-fexcore-mov-segments.nro; do
  ha=$(sha256sum "$W/a/out/$f" | cut -d' ' -f1); hb=$(sha256sum "$W/b/out/$f" | cut -d' ' -f1)
  echo "$f A=${ha:0:16} B=${hb:0:16} $([ "$ha" = "$hb" ] && echo IDENTICAL || echo DIFFERENT)"
done
python3 -I "$D/harness/compare_builds.py" "$W/a/out/fexcore-harness.elf" "$W/b/out/fexcore-harness.elf" --src-a "$W/a/src" --src-b "$W/b/src"
cmp "$W/a/out/fexcore-horizon-pkg/SHA256SUMS" "$W/b/out/fexcore-horizon-pkg/SHA256SUMS"
