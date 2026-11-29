#!/bin/bash
# Deliverable for composition (E2): $OUT/fexcore-horizon-pkg/
#   lib/libfexcore_horizon.a    FEXCore + SoftFloat + cephes + xxhash, clang-19, Cortex-A78C, PIC, no exceptions
#   include/                    headers to compile against (FEXCore public headers, generated config/IR headers, fmt,
#                               unordered_dense, CodeEmitter, FEXHeaderUtils) - flat copies, same -I layout as common.sh
#   flags.txt                   exact compile flags used for the library (a consumer must match -D FEX_HORIZON etc.)
#   MANIFEST.json               base SHA, patch SHA256, artifact SHA256, toolchain versions
# Link recipe for a devkitA64 g++ link: see harness/build_harness.sh (libs: -lkaihen -lnx, plus eh_stubs.cpp which keeps
# libgcc's unwinder out of the NRO). Never copy this package into integration/me1 from here: composition is E2's.
. "$(dirname "${BASH_SOURCE[0]}")/common.sh"
PKG="$OUT/fexcore-horizon-pkg"
rm -rf "$PKG"; mkdir -p "$PKG/lib" "$PKG/include"
cp "$OUT/libfexcore_horizon.a" "$PKG/lib/"
for d in FEXCore/include FEXHeaderUtils CodeEmitter External/fmt/include External/unordered_dense/include External/xxhash \
         External/cephes/include External/SoftFloat-3e/include; do
  mkdir -p "$PKG/include/$d"; rsync -a --include='*/' --include='*.h' --include='*.hpp' --include='*.inl' --include='*.inc' \
    --exclude='*' "$FEX_SRC/$d/" "$PKG/include/$d/"
done
mkdir -p "$PKG/include/generated/include" "$PKG/include/generated/generated"
rsync -a "$GEN/include/" "$PKG/include/generated/include/"
rsync -a --exclude=FEX.1 "$GEN/generated/" "$PKG/include/generated/generated/"
mkdir -p "$PKG/include/Horizon"; rsync -a "$FEX_SRC/Horizon/compat/" "$PKG/include/Horizon/compat/"
printf '%s\n' "${DEFS[@]}" > "$PKG/flags.txt"
printf '%s\n' "${TARGET_FLAGS[@]}" -std=gnu++20 >> "$PKG/flags.txt"
LIB_SHA="$(sha256sum "$PKG/lib/libfexcore_horizon.a" | cut -d' ' -f1)"
PATCH_SHA="$(sha256sum "$HZ_DIR/patches/fexcore-horizon.patch" | cut -d' ' -f1)"
cat > "$PKG/MANIFEST.json" <<EOF
{
  "name": "fexcore-horizon",
  "base_repo": "https://github.com/ke7in-zz/FEX",
  "base_sha": "957754da7c8a80cc77b1956b62fc957a25664d23",
  "patch_sha256": "$PATCH_SHA",
  "library_sha256": "$LIB_SHA",
  "compiler": "$($CLANGXX --version | head -1)",
  "linker_toolchain": "devkitA64 $($A64/bin/aarch64-none-elf-g++ --version | head -1)",
  "cpu": "$SW2_CPU",
  "status": "compiles and links for Switch 2; NOT executed on hardware (JIT probe pending)",
  "supported": ["x86-64 guest, one thread, immutable code, run until HLT, register compare"],
  "not_supported": ["signals", "self-modifying code", "guest faults", "misaligned atomics", "multithreaded guests",
                    "syscalls/HLE", "code caching", "JIT temp-buffer overflow detection", "thread suspend/interrupt"]
}
EOF
( cd "$PKG" && find . -type f | wc -l | sed 's/^/files: /' )
du -sh "$PKG" | cut -f1 | sed 's/^/size: /'
cat "$PKG/MANIFEST.json" | head -8
