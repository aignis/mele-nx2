#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
export DEVKITPRO="${DEVKITPRO:-/opt/devkitpro}"
export PATH="$DEVKITPRO/devkitA64/bin:$DEVKITPRO/tools/bin:$PATH"
make -B -j"${JOBS:-2}"
sha256sum probe-present-modes.nro probe-present-modes.elf
