#!/usr/bin/env bash
# Run in WSL; dependencies are the sealed NRO27 and T171 closures under /home/icasula.
# Usage: bash tests/t292_gc/recipe.sh /home/icasula/t292-new-bank [0|2816|3072] [0|1]
set -euo pipefail
repo="$(cd "$(dirname "$0")/../.." && pwd)"
out="${1:?supply a new absolute output directory under /home/icasula}"
case "$out" in /home/icasula/*) ;; *) exit 2;; esac
mkdir "$out"
python3 "$repo/scripts/t292_build_library.py" --output "$out/library" --budget-mib "${2:-0}" --gc "${3:-1}"
python3 "$repo/tests/t292_gc/build_pc.py" --output "$out/pc-on-bank-r3" --gc 1 --budget-mib 1
python3 "$repo/tests/t292_gc/build_pc.py" --output "$out/pc-off-bank-r3" --gc 0 --budget-mib 1
python3 "$repo/tests/t292_gc/run_pc.py" --root "$out"
