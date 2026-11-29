#!/bin/bash
# Host regression for the mov.asm R15 failure (config order), WSL/Linux x86-64, clang-19, cmake, ninja, git, network.
#   bash tools/fexcore_horizon/harness/sim_regression.sh
# Builds FEXCore (ARM64 JIT) from the macOS-port base SHA with FEX's vixl simulator and runs harness/sim_mov.cpp:
#   sim_mov          (MovHarness::ConfigureCore, what fexhz_harness.cpp runs)  must PASS  -> R15 = 0xdeadbeefbad0dad1
#   sim_mov legacy   (T1057 order: Config::Set before ReloadMetaLayer)         must FAIL  -> R15 = 0, other four match
# The script exits non-zero unless exactly that happens. It does not touch the console or any NRO.
# Env: SIM (work dir, default /home/icasula/fexhz-sim), MACOS_SRC (checkout of the base SHA), JOBS.
set -euo pipefail
HZ="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
SIM="${SIM:-/home/icasula/fexhz-sim}"
MACOS_SRC="${MACOS_SRC:-/home/icasula/e3-t1001/fex-macos}"
BASE_SHA=957754da7c8a80cc77b1956b62fc957a25664d23
JOBS="${JOBS:-$(nproc)}"
[ "$(git -C "$MACOS_SRC" rev-parse HEAD)" = "$BASE_SHA" ] && [ -z "$(git -C "$MACOS_SRC" status --porcelain --ignore-submodules=all)" ] || { echo "MACOS_SRC is not a clean checkout of $BASE_SHA"; exit 1; }
mkdir -p "$SIM"
S="$SIM/src"
if [ ! -f "$SIM/.src-ready" ]; then
  rm -rf "$S"; mkdir -p "$S"
  rsync -a --exclude=.git "$MACOS_SRC/" "$S/" # working tree: carries the checked-out fmt/xxhash/unordered_dense submodules
  fetch() { # dir url sha (the two submodules this tree needs and the archive does not carry)
    rm -rf "$S/External/$1"; mkdir -p "$S/External/$1"
    git -C "$S/External/$1" init -q; git -C "$S/External/$1" fetch -q --depth 1 "$2" "$3"; git -C "$S/External/$1" checkout -q FETCH_HEAD
  }
  fetch vixl https://github.com/FEX-Emu/vixl.git 585d860b12cdfc3a72f5fdad5e02e4d50a64c014
  fetch range-v3 https://github.com/ericniebler/range-v3.git ca1388fb9da8e69314dda222dc7b139ca84e092f
  sed -i 's/set(FEX_DARWIN_CORE_ONLY FALSE)/set(FEX_DARWIN_CORE_ONLY TRUE)/' "$S/CMakeLists.txt" # FEXCore only
  touch "$SIM/.src-ready"
fi
# Harness blob (unittests/ASM/mov.asm -> mov_blob.inc) from the same tree.
mkdir -p "$SIM/blob"
sed -e '/^%ifdef CONFIG/,/^%endif/d' -e 's/;.*$//' -e 's/\bqword\b//g' "$S/unittests/ASM/mov.asm" | grep -v '^[[:space:]]*$' \
  | { echo ".intel_syntax noprefix"; cat; } > "$SIM/blob/mov.s"
llvm-mc-19 -triple=x86_64-unknown-none -filetype=obj -o "$SIM/blob/mov.o" "$SIM/blob/mov.s"
llvm-objcopy-19 -O binary --only-section=.text "$SIM/blob/mov.o" "$SIM/blob/mov.bin"
{ echo "static constexpr unsigned char kMovCode[] = {"; od -An -v -tx1 "$SIM/blob/mov.bin" | sed -E 's/ ([0-9a-f]{2})/0x\1, /g'; echo "};"; } > "$SIM/blob/mov_blob.inc"
cp "$HZ/harness/sim_mov.cpp" "$SIM/sim_mov.cpp"
if ! grep -q sim_mov "$S/CMakeLists.txt"; then
  cat >> "$S/CMakeLists.txt" <<EOF

add_executable(sim_mov $SIM/sim_mov.cpp)
target_include_directories(sim_mov PRIVATE $HZ/harness $SIM/blob)
target_link_libraries(sim_mov PRIVATE -Wl,--start-group FEXCore FEXCore_Base vixl fmt::fmt JemallocDummy rpmalloc -Wl,--end-group)
EOF
fi
mkdir -p "$SIM/build"; cd "$SIM/build"
[ -f build.ninja ] || cmake -G Ninja -S "$S" -B . -DCMAKE_BUILD_TYPE=Release -DCMAKE_C_COMPILER=clang-19 -DCMAKE_CXX_COMPILER=clang++-19 \
  -DCMAKE_DISABLE_FIND_PACKAGE_fmt=ON -DCMAKE_DISABLE_FIND_PACKAGE_range-v3=ON -DCMAKE_CXX_SCAN_FOR_MODULES=OFF \
  -DENABLE_X86_HOST_DEBUG=ON -DENABLE_VIXL_SIMULATOR=ON -DENABLE_VIXL_DISASSEMBLER=ON -DBUILD_TESTING=OFF -DENABLE_LTO=OFF \
  -DBUILD_THUNKS=OFF -DENABLE_JEMALLOC=OFF -DENABLE_JEMALLOC_GLIBC_ALLOC=OFF > cmake.log
ninja -j"$JOBS" sim_mov > ninja.log 2>&1 || { tail -20 ninja.log; exit 1; }

set +e
./Bin/sim_mov > fixed.log 2>&1;  FIXED=$?
./Bin/sim_mov legacy > legacy.log 2>&1; LEGACY=$?
./Bin/sim_mov dis > fixed.dis.log 2>&1
./Bin/sim_mov legacy dis > legacy.dis.log 2>&1
set -e
echo "--- ConfigureCore (rc=$FIXED)"; cat fixed.log
echo "--- legacy order  (rc=$LEGACY)"; cat legacy.log
[ "$FIXED" = 0 ] || { echo "REGRESSION: fixed order does not PASS"; exit 1; }
[ "$LEGACY" = 4 ] && grep -q 'DIFF gpr15 got 0x0000000000000000' legacy.log && [ "$(grep -c '^OK ' legacy.log)" = 4 ] \
  || { echo "REGRESSION: legacy order no longer reproduces R15=0 (test is not discriminating)"; exit 1; }
echo "sim_regression: PASS (fixed passes five registers; legacy order reproduces R15=0)"
echo "emitted code: $SIM/build/fixed.dis.log, legacy.dis.log"
