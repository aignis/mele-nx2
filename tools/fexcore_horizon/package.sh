#!/bin/bash
# Deliverable for composition (E2) and its receipt: $OUT/fexcore-horizon-pkg/
#   lib/libfexcore_horizon.a    FEXCore + SoftFloat + cephes + xxhash, clang-19, Cortex-A78C, PIC, no exceptions
#   elf/fexcore-harness.elf     linked harness (symbols, for addr2line/objdump) and elf/fexcore-harness.map (linker map)
#   include/                    headers to compile against (FEXCore public headers, generated config/IR headers, fmt,
#                               unordered_dense, CodeEmitter, FEXHeaderUtils, Horizon compat) - same -I layout as common.sh
#   src/patches/                the exact patch applied to the base SHA (fetch.sh reproduces the source tree from it)
#   src/harness/                harness + NRO shell sources, build scripts (the tools/fexcore_horizon tree)
#   flags.txt                   compile flags of the library
#   check_nro.log               scripts/check_nro.py on the scratch NRO (if CHECK_NRO is set)
#   receipt.json                one unambiguous identity: commit, base SHA, patch/lib/ELF/map/NRO SHA256 and sizes
# There is deliberately NO .nro inside the package: the harness NRO is a scratch artifact for the pending console run and
# is not a delivery. Its hash is in the receipt for identification only. Composition into integration/me1 is E2's.
. "$(dirname "${BASH_SOURCE[0]}")/common.sh"
PKG="$OUT/fexcore-horizon-pkg"
rm -rf "$PKG"; mkdir -p "$PKG/lib" "$PKG/include" "$PKG/elf" "$PKG/src"
cp "$OUT/libfexcore_horizon.a" "$PKG/lib/"
cp "$OUT/fexcore-harness.elf" "$OUT/fexcore-harness.map" "$PKG/elf/"
for d in FEXCore/include FEXHeaderUtils CodeEmitter External/fmt/include External/unordered_dense/include External/xxhash \
         External/cephes/include External/SoftFloat-3e/include; do
  mkdir -p "$PKG/include/$d"; rsync -a --include='*/' --include='*.h' --include='*.hpp' --include='*.inl' --include='*.inc' \
    --exclude='*' "$FEX_SRC/$d/" "$PKG/include/$d/"
done
mkdir -p "$PKG/include/generated/include" "$PKG/include/generated/generated"
rsync -a "$GEN/include/" "$PKG/include/generated/include/"
rsync -a --exclude=FEX.1 "$GEN/generated/" "$PKG/include/generated/generated/"
mkdir -p "$PKG/include/Horizon"; rsync -a "$FEX_SRC/Horizon/compat/" "$PKG/include/Horizon/compat/"
mkdir -p "$PKG/src/patches"; cp "$HZ_DIR/patches/fexcore-horizon.patch" "$PKG/src/patches/"
rsync -a --exclude='patches' "$HZ_DIR/" "$PKG/src/tools_fexcore_horizon/"
cp "$OUT/gen/harness/mov.s" "$OUT/gen/harness/mov.bin" "$PKG/src/"
printf '%s\n' "${DEFS[@]}" > "$PKG/flags.txt"
printf '%s\n' "${TARGET_FLAGS[@]}" -std=gnu++20 >> "$PKG/flags.txt"
if [ -n "${CHECK_NRO:-}" ] && [ -f "$OUT/fexcore-harness.nro" ]; then
  python3 -I "$CHECK_NRO" "$OUT/fexcore-harness.nro" > "$PKG/check_nro.log" 2>&1 || true
fi
sha() { sha256sum "$1" | cut -d' ' -f1; }
COMMIT="${RECEIPT_COMMIT:-$(git -C "$HZ_DIR" rev-parse HEAD 2>/dev/null || echo unknown)}"
DIRTY="$(git -C "$HZ_DIR" status --porcelain -- "$HZ_DIR" 2>/dev/null | wc -l)"
CHECK="$(grep -E '^RESULT' "$PKG/check_nro.log" 2>/dev/null | head -1 || true)"
cat > "$PKG/receipt.json" <<EOF
{
  "name": "fexcore-horizon",
  "task": "T1026",
  "port_commit": "$COMMIT",
  "port_tree_uncommitted_files": $DIRTY,
  "base_repo": "https://github.com/ke7in-zz/FEX",
  "base_sha": "957754da7c8a80cc77b1956b62fc957a25664d23",
  "patch": {"file": "src/patches/fexcore-horizon.patch", "sha256": "$(sha "$PKG/src/patches/fexcore-horizon.patch")"},
  "library": {"file": "lib/libfexcore_horizon.a", "bytes": $(stat -c %s "$PKG/lib/libfexcore_horizon.a"), "sha256": "$(sha "$PKG/lib/libfexcore_horizon.a")"},
  "elf": {"file": "elf/fexcore-harness.elf", "bytes": $(stat -c %s "$PKG/elf/fexcore-harness.elf"), "sha256": "$(sha "$PKG/elf/fexcore-harness.elf")"},
  "map": {"file": "elf/fexcore-harness.map", "bytes": $(stat -c %s "$PKG/elf/fexcore-harness.map"), "sha256": "$(sha "$PKG/elf/fexcore-harness.map")"},
  "scratch_nro": {"not_a_delivery": true, "bytes": $(stat -c %s "$OUT/fexcore-harness.nro"), "sha256": "$(sha "$OUT/fexcore-harness.nro")", "check_nro": "$CHECK"},
  "compiler": "$($CLANGXX --version | head -1)",
  "linker_toolchain": "devkitA64 $($A64/bin/aarch64-none-elf-g++ --version | head -1)",
  "cpu": "$SW2_CPU",
  "reproducible": "hashes are independent of source, output and script location (file/debug prefix maps, ar D); see repro_check.sh",
  "status": "compiles and links for Switch 2; NOT executed on hardware. JIT Horizon v2 probe passed ARENA_OK/THREAD_OK/RECYCLE_OK but kaihenJitPublishRanges is unobserved",
  "supported": ["x86-64 guest, one thread, immutable code, run until HLT, register compare (mov.asm)"],
  "not_supported": ["signals", "self-modifying code", "guest faults", "misaligned atomics", "multithreaded guests",
                    "syscalls/HLE", "code caching", "JIT temp-buffer overflow detection", "thread suspend/interrupt"]
}
EOF
( cd "$PKG" && find . -type f | wc -l | sed 's/^/files: /' )
du -sh "$PKG" | cut -f1 | sed 's/^/size: /'
cat "$PKG/receipt.json"
