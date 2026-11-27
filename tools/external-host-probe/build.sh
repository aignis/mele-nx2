#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
export DEVKITPRO="${DEVKITPRO:-/opt/devkitpro}"
export PATH="$DEVKITPRO/devkitA64/bin:$DEVKITPRO/tools/bin:$PATH"
python3 shader/generate.py
make -B -j"${JOBS:-2}"
sha256sum probe-imported-vs-devlocal.nro probe-imported-vs-devlocal.elf
