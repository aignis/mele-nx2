#!/bin/bash
# Build FEXCore (+ SoftFloat, cephes, xxhash) for Horizon (Switch 2) as one static library:
#   $OUT/libfexcore_horizon.a
# Compiler: clang-19 (FEX does not build with GCC). Link-time toolchain: devkitA64.
#   env: FEX_SRC OUT CLANGXX JOBS FORCE=1
. "$(dirname "${BASH_SOURCE[0]}")/common.sh"

bash "$HZ_DIR/gen.sh" > /dev/null
mkdir -p "$OBJ/core" "$OBJ/ext"
jobs_file="$OUT/jobs.txt"; : > "$jobs_file"
add_job() { echo "$1|$2|$3" >> "$jobs_file"; }

# --- FEXCore ---
while read -r f; do
  case "$f" in \#*|"") continue;; esac
  add_job cxx "$FEX_SRC/FEXCore/Source/$f" "$OBJ/core/$(echo "${f%.cpp}" | tr / _).o"
done < "$HZ_DIR/sources.txt"

# --- xxhash ---
add_job c "$FEX_SRC/External/xxhash/xxhash.c" "$OBJ/ext/xxhash.o"

# --- cephes 128-bit ---
for f in "$FEX_SRC"/External/cephes/src/128bit/*.c; do add_job c "$f" "$OBJ/ext/cephes_$(basename "${f%.c}").o"; done
add_job cxx "$FEX_SRC/External/cephes/src/128bit/Impl.cpp" "$OBJ/ext/cephes_Impl.o"

# --- SoftFloat-3e (file list taken from its CMakeLists.txt) ---
while read -r f; do add_job c "$FEX_SRC/External/SoftFloat-3e/$f" "$OBJ/ext/sf_$(basename "${f%.c}").o"; done \
  < <(grep -oE 'src/[A-Za-z0-9_]+\.c' "$FEX_SRC/External/SoftFloat-3e/CMakeLists.txt" | sort -u)

# No dependency tracking: if any header/inline file changed since the last library, rebuild everything.
if [ -f "$OUT/libfexcore_horizon.a" ] && [ -z "${FORCE:-}" ]; then
  changed="$(find "$FEX_SRC/FEXCore" "$FEX_SRC/CodeEmitter" "$FEX_SRC/FEXHeaderUtils" "$HZ_DIR/common.sh" \
    \( -name '*.h' -o -name '*.inl' -o -name '*.inc' -o -name common.sh \) -newer "$OUT/libfexcore_horizon.a" -print -quit)"
  if [ -n "$changed" ]; then
    FORCE=1
    echo "headers changed ($changed): full rebuild"
  fi
fi
export HZ_DIR FEX_SRC OUT FORCE="${FORCE:-}"
xargs -a "$jobs_file" -d '\n' -P "$JOBS" -I{} bash "$HZ_DIR/job.sh" {} || { echo "build failed"; exit 1; }

rm -f "$OUT/libfexcore_horizon.a"
"$A64/bin/aarch64-none-elf-ar" rcsD "$OUT/libfexcore_horizon.a" $(cut -d'|' -f3 "$jobs_file" | tr '\n' ' ')
ls -l "$OUT/libfexcore_horizon.a"
