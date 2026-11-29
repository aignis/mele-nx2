#!/bin/bash
# Build the FEXCore Horizon harness: $OUT/fexcore-harness.elf (+ .nro with --nro). Needs libfexcore_horizon.a (build.sh).
#   FEXCore side + harness: clang-19 (same flags/TLS rewrite as build.sh)
#   NRO shell + kaiHEN backend: devkitA64 g++ (they use libnx / kaihen.h)
. "$(dirname "${BASH_SOURCE[0]}")/../common.sh"
H="$HZ_DIR/harness"
HO="$OBJ/harness"; mkdir -p "$HO"

bash "$H/mkblob.sh" > /dev/null
export HZ_DIR FEX_SRC OUT
# Harness core through the same job runner as the library (clang + TLS rewrite). The blob include dir comes along.
CXXFLAGS_EXTRA="-I$GEN/harness -I$H"
( . "$HZ_DIR/common.sh"
  CXXFLAGS_ALL+=(-I"$GEN/harness" -I"$H")
  s="$HO/fexhz_harness.s"
  "$CLANGXX" "${CXXFLAGS_ALL[@]}" -S -o "$s.raw" "$H/fexhz_harness.cpp" || exit 1
  sed -E 's/^([[:space:]]*)mrs[[:space:]]+(x[0-9]+),[[:space:]]*TPIDR_EL0/\1mrs\t\2, TPIDRRO_EL0\n\1ldr\t\2, [\2, #504]/I' "$s.raw" > "$s"
  "$CLANGXX" --target=aarch64-none-elf "$SW2_CPU" "-fdebug-prefix-map=$OUT=/out" -c -o "$HO/fexhz_harness.o" "$s" ) || { echo "harness compile failed"; exit 1; }

GXX="$A64/bin/aarch64-none-elf-g++"
GFLAGS=("$SW2_CPU" "-ffile-prefix-map=$FEX_SRC=/fex" "-ffile-prefix-map=$HZ_DIR=/hz" "-ffile-prefix-map=$OUT=/out" -mtp=soft -fPIE -O2 -g -Wall -Wextra -ffunction-sections -std=gnu++20 -D__SWITCH__ -D__SWITCH2__
        -isystem "$DEVKITPRO/libounce/include" -isystem "$DEVKITPRO/libnx/include" -isystem "$DEVKITPRO/portlibs/switch2/include"
        -isystem "$DEVKITPRO/portlibs/switch/include" -I"$FEX_SRC/FEXCore/include" -I"$H")
for f in nro_main kaihen_backend eh_stubs; do
  "$GXX" "${GFLAGS[@]}" -c "$H/$f.cpp" -o "$HO/$f.o" || { echo "compile failed: $f"; exit 1; }
done

ELF="$OUT/fexcore-harness.elf"
"$GXX" -specs="$DEVKITPRO/libounce/switch.specs" -g "$SW2_CPU" -mtp=soft -fPIE -Wl,-Map,"$OUT/fexcore-harness.map" \
  -o fexcore-harness.elf obj/harness/{nro_main,kaihen_backend,eh_stubs,fexhz_harness}.o libfexcore_horizon.a \
  -L"$DEVKITPRO/portlibs/switch2/lib" -L"$DEVKITPRO/libounce/lib" -L"$DEVKITPRO/libnx/lib" -lkaihen -lnx || { echo "link failed"; exit 1; }
ls -l "$ELF"

if [ "${1:-}" = "--nro" ]; then
  "$DEVKITPRO/tools/bin/nacptool" --create "FEXCore mov segments" "me1-sw2" "0.1" "$OUT/fexcore-harness.nacp" > /dev/null
  "$DEVKITPRO/tools/bin/elf2nro" "$ELF" "$OUT/probe-fexcore-mov-segments.nro" --nacp="$OUT/fexcore-harness.nacp"
  ls -l "$OUT/probe-fexcore-mov-segments.nro"
fi
