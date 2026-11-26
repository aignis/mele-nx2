#!/usr/bin/env bash
set -euo pipefail
repo="$(cd "$(dirname "$0")/../.." && pwd)"
out="${1:?new output directory}"
mkdir -p "$(dirname "$out")"
mkdir "$out"
python3 "$repo/tests/t338/policies.py"
python3 "$repo/tests/t338/test_ring.py"
python3 "$repo/tests/t338/test_sample.py"
python3 "$repo/scripts/t32_build_library.py" --output "$out/library"
python3 "$repo/tests/t338/build_pc.py" --output "$out/pc-on-bank-r3" --gc 1 --budget-mib 1
python3 "$repo/tests/t338/build_pc.py" --output "$out/pc-off-bank-r3" --gc 0 --budget-mib 1
python3 "$repo/tests/t292_gc/run_pc.py" --root "$out"
python3 "$repo/tests/t338/verify.py" --root "$out"
