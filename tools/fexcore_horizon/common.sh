#!/bin/bash
# FEXCore for Horizon (Switch 2, libounce) - shared build environment.
# Source this from the other scripts in this directory. Linux/WSL only.
#
# FEX_SRC : FEX checkout at the pinned base SHA with patches/ applied (see fetch.sh)
# OUT     : build output root
set -euo pipefail

HZ_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
FEX_SRC="${FEX_SRC:-/home/icasula/e3-t1001/src}"
OUT="${OUT:-/home/icasula/e3-t1001/out}"
DEVKITPRO="${DEVKITPRO:-/opt/devkitpro}"; export DEVKITPRO
A64="$DEVKITPRO/devkitA64"
CLANG="${CLANG:-clang-19}"
CLANGXX="${CLANGXX:-clang++-19}"
JOBS="${JOBS:-$(nproc)}"

mkdir -p "$OUT"
cd "$OUT" # fixed working directory (DWARF comp dir); every other path is absolute
GEN="$OUT/gen"
OBJ="$OUT/obj"

# --- target flags --------------------------------------------------------------------------------------------------
# Same CPU as libounce's switch2_cpu.mk (Cortex-A78C). clang cannot express devkitA64's "-mtp=soft"
# (libounce readtp.o: x0 = *(tpidrro_el0 + 504)); TLS accesses are rewritten from `mrs xN, TPIDR_EL0` after
# compilation, see compile_one() in build.sh.
SW2_CPU="$(sed -n 's/^SWITCH2_CPU[[:space:]]*:=[[:space:]]*//p' "$DEVKITPRO/libounce/switch2_cpu.mk")"
CXX_STD="$A64/aarch64-none-elf/include/c++/15.2.0"

TARGET_FLAGS=(
  --target=aarch64-none-elf
  "$SW2_CPU"
  -mtp=el0
  -ftls-model=local-exec
  -fPIC
  -fno-exceptions
  -fno-strict-aliasing
  -ffunction-sections -fdata-sections
  -fwrapv
  -O2 -g1
  # Reproducibility: no build location in the output (__FILE__ strings, DWARF names, comp dir).
  "-ffile-prefix-map=$FEX_SRC=/fex"
  "-ffile-prefix-map=$HZ_DIR=/hz"
  "-ffile-prefix-map=$OUT=/out"
)
SYS_INC=(
  -isystem "$FEX_SRC/Horizon/compat"
  -nostdinc++
  -isystem "$CXX_STD"
  -isystem "$CXX_STD/aarch64-none-elf"
  -isystem "$CXX_STD/backward"
  -isystem "$A64/aarch64-none-elf/include"
  -isystem "$DEVKITPRO/libounce/include"
  -isystem "$DEVKITPRO/portlibs/switch2/include"
)
DEFS=(
  -D__SWITCH__=1 -D__SWITCH2__=1
  -DFEX_HORIZON=1
  -DJIT_ARM64
  -DARCHITECTURE_arm64=1
  -DFEX_PRESERVE_ALL_ATTR=
  -DFEX_HAS_PRESERVE_ALL_ATTR=0
  "-DFEXCORE_PRESERVE_ALL_ATTR="
  -DFEXCORE_HAS_PRESERVE_ALL_ATTR=0
  -DHAS_PROGRAM_INVOCATION_NAME=0
  -DFEX_DISABLE_TELEMETRY=1
  -D_LARGEFILE64_SOURCE
  -DFMT_HEADER_ONLY=1
)
INCS=(
  -I"$FEX_SRC/FEXCore/include"
  -I"$FEX_SRC/FEXCore/Source"
  -I"$GEN/include"
  -I"$GEN/FEXCore/Source"
  -I"$GEN/generated"
  -I"$FEX_SRC/FEXHeaderUtils"
  -I"$FEX_SRC/CodeEmitter"
  -I"$FEX_SRC/External/fmt/include"
  -I"$FEX_SRC/External/xxhash"
  -I"$FEX_SRC/External/unordered_dense/include"
  -I"$FEX_SRC/External/cephes/include"
  -I"$FEX_SRC/External/SoftFloat-3e/include"
)
CXXFLAGS_ALL=("${TARGET_FLAGS[@]}" -std=gnu++20 "${SYS_INC[@]}" "${DEFS[@]}" "${INCS[@]}"
              -Wall -Wno-trigraphs -Wno-unused-command-line-argument)
CFLAGS_ALL=("${TARGET_FLAGS[@]}" -std=gnu11 "${SYS_INC[@]}" "${DEFS[@]}" "${INCS[@]}" -Wno-unused-command-line-argument)
