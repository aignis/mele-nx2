#!/bin/bash
# One compile job: job.sh "lang|source|object". Used by build.sh through xargs.
. "$(dirname "${BASH_SOURCE[0]}")/common.sh"

# TLS: libounce's -mtp=soft reads the thread pointer as *(tpidrro_el0 + 504) (readtp.o). clang can only read
# TPIDR_EL0, which Horizon leaves unset, so the compiler output is rewritten before assembling. Every
# `mrs xN, TPIDR_EL0` becomes the two-instruction libounce form. local-exec TLS never reads the register otherwise.
rewrite_tp() {
  sed -E 's/^([[:space:]]*)mrs[[:space:]]+(x[0-9]+),[[:space:]]*TPIDR_EL0/\1mrs\t\2, TPIDRRO_EL0\n\1ldr\t\2, [\2, #504]/I' "$1"
}

IFS='|' read -r lang src obj <<< "$1"
EXTRA=()
case "$src" in
  */cephes/*) EXTRA=(-fno-builtin) ;;
  */SoftFloat-3e/*) EXTRA=(-DSOFTFLOAT_BUILTIN_CLZ=1 "-DINLINE=static inline" -DINLINE_LEVEL=4 -DSOFTFLOAT_FAST_INT64=1
                           -DSOFTFLOAT_FAST_DIV32TO16=1 -DSOFTFLOAT_FAST_DIV64TO32=1
                           -I"$FEX_SRC/External/SoftFloat-3e/include/SoftFloat-3e") ;;
esac
if [ "$lang" = cxx ]; then cc="$CLANGXX"; flags=("${CXXFLAGS_ALL[@]}"); else cc="$CLANG"; flags=("${CFLAGS_ALL[@]}"); fi
if [ -z "${FORCE:-}" ] && [ -f "$obj" ] && [ "$obj" -nt "$src" ] && [ "$obj" -nt "$HZ_DIR/common.sh" ]; then exit 0; fi
s="${obj%.o}.s"
"$cc" "${flags[@]}" "${EXTRA[@]}" -S -o "$s.raw" "$src" || { echo "COMPILE FAIL $src"; exit 1; }
rewrite_tp "$s.raw" > "$s"
"$cc" --target=aarch64-none-elf "$SW2_CPU" "-fdebug-prefix-map=$OUT=/out" -c -o "$obj" "$s" || { echo "ASSEMBLE FAIL $src"; exit 1; }
rm -f "$s.raw"
