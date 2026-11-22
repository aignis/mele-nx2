#!/bin/bash
# Compile production Switch units without linking/replacing a console candidate.
set -euo pipefail
root=$(cd "$(dirname "$0")/.." && pwd)
build=$(realpath -m "$1")
source /opt/devkitpro/devkita64.sh
export DEVKITPRO=/opt/devkitpro
mkdir -p "$build"
make -C "$build" -f "$root/runtime/switch/Makefile.runtime-lift" GFX=1 GFX_TARGET="$(basename "$build")" BUILD="$(basename "$build")" DEPSDIR="$build" TOPDIR="$root/runtime/switch" ROOT="$root" me1_replay.o lift_nro_io.o
