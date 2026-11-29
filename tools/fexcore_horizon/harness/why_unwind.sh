#!/bin/bash
# Diagnostic: relink with duplicates allowed to get a map, then show which references pull the C++ unwinder members.
. "$(dirname "${BASH_SOURCE[0]}")/../common.sh"
H="$HZ_DIR/harness"
HO="$OBJ/harness"
GXX="$A64/bin/aarch64-none-elf-g++"
"$GXX" -specs="$DEVKITPRO/libounce/switch.specs" "$SW2_CPU" -mtp=soft -fPIE -Wl,--allow-multiple-definition -Wl,-Map,"$OUT/why.map" \
  -o "$OUT/why.elf" "$HO/nro_main.o" "$HO/kaihen_backend.o" "$HO/eh_stubs.o" "$HO/fexhz_harness.o" "$OUT/libfexcore_horizon.a" \
  -L"$DEVKITPRO/portlibs/switch2/lib" -L"$DEVKITPRO/libounce/lib" -L"$DEVKITPRO/libnx/lib" -lkaihen -lnx > /dev/null 2>&1
awk '/^Archive member included/{f=1} /^Discarded input sections/{f=0} f' "$OUT/why.map" \
  | grep -A1 -E '\((eh_catch|eh_personality|eh_throw|eh_alloc|eh_call_terminate|eh_terminate|eh_globals|eh_ptr|eh_exception|vterminate|unwind-dw2|unwind-c|unwind-pe|gthr-default|emutls)\.o\)' \
  | grep -v '^--' | sed -E 's|/opt/devkitpro/devkitA64/lib/gcc/aarch64-none-elf/15.2.0/(\.\./)*aarch64-none-elf/lib/pic/||g; s|/opt/devkitpro/devkitA64/lib/gcc/aarch64-none-elf/15.2.0/pic/||g'
