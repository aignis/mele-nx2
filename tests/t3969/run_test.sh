#!/usr/bin/env bash
set -euo pipefail

REPO_DIR="${1:-$(cd "$(dirname "$0")/../.." && pwd)}"
STAGE="/home/icasula/t3969-test"

rm -rf "$STAGE"
mkdir -p "$STAGE/src/runtime/switch/source" \
         "$STAGE/src/runtime/switch/test" \
         "$STAGE/src/runtime/switch/profiler" \
         "$STAGE/src/runtime/switch/savedata" \
         "$STAGE/src/runtime/switch/frozen_aux" \
         "$STAGE/src/runtime/bare" \
         "$STAGE/src/renderer/switch_videocore/diagnostics" \
         "$STAGE/src/renderer/replay" \
         "$STAGE/src/renderer/base133/layers" \
         "$STAGE/src/renderer/base133/base" \
         "$STAGE/src/third_party/shadps4_shader/include" \
         "$STAGE/src/third_party/noncorpus" \
         "$STAGE/src/tests/t3969" \
         "$STAGE/build"

cp -r "$REPO_DIR/runtime/switch/source/." "$STAGE/src/runtime/switch/source/"
cp -r "$REPO_DIR/runtime/switch/test/." "$STAGE/src/runtime/switch/test/"
cp -r "$REPO_DIR/runtime/switch/profiler/." "$STAGE/src/runtime/switch/profiler/"
cp -r "$REPO_DIR/runtime/switch/savedata/." "$STAGE/src/runtime/switch/savedata/"
cp -r "$REPO_DIR/runtime/switch/frozen_aux/." "$STAGE/src/runtime/switch/frozen_aux/"
cp -r "$REPO_DIR/runtime/bare/." "$STAGE/src/runtime/bare/"
cp -r "$REPO_DIR/renderer/switch_videocore/diagnostics/." "$STAGE/src/renderer/switch_videocore/diagnostics/"
if [ -d "$REPO_DIR/renderer/replay" ]; then
    cp -r "$REPO_DIR/renderer/replay/." "$STAGE/src/renderer/replay/"
fi
cp -r "$REPO_DIR/renderer/base133/layers/." "$STAGE/src/renderer/base133/layers/"
cp -r "$REPO_DIR/renderer/base133/base/." "$STAGE/src/renderer/base133/base/"
cp -r "$REPO_DIR/third_party/shadps4_shader/include/." "$STAGE/src/third_party/shadps4_shader/include/"
for d in spdlog fmt headers generated sirit miniz glslang; do
    cp -r "$REPO_DIR/third_party/noncorpus/$d" "$STAGE/src/third_party/noncorpus/"
done
cp "$REPO_DIR/tests/t3969/test_async_munmap_drain.c" "$STAGE/src/tests/t3969/"

INC=(
    -I"$STAGE/src/runtime/switch/source"
    -I"$STAGE/src/runtime/switch/profiler"
    -I"$STAGE/src/runtime/switch/savedata"
    -I"$STAGE/src/runtime/bare"
)

for async_mode in 0 1; do
    echo "[1/3] Running test_async_munmap_drain (LIFT_EXPERIMENT_ASYNC_PRESENT=$async_mode)"
    gcc -std=gnu11 -O2 -Wall -Wextra -Wno-unused-parameter -pthread \
        -DLIFT_VIDEOCORE -DLIFT_SYNC_CHECKS -DLIFT_EXPERIMENT_ASYNC_PRESENT="$async_mode" \
        "${INC[@]}" \
        "$STAGE/src/tests/t3969/test_async_munmap_drain.c" \
        "$STAGE/src/runtime/switch/source/lift_async_present.c" \
        "$STAGE/src/runtime/switch/source/lift_videoout.c" \
        "$STAGE/src/runtime/switch/source/sw_libc_shims125.c" \
        "$STAGE/src/runtime/switch/source/lift_sync.c" \
        "$STAGE/src/runtime/switch/savedata/lift_savedata.c" \
        -o "$STAGE/build/test_async_munmap_drain_${async_mode}"
    timeout 15s "$STAGE/build/test_async_munmap_drain_${async_mode}"

    if [ "$async_mode" -eq 1 ]; then early_modes=(0 1); else early_modes=(0); fi
    for early_mode in "${early_modes[@]}"; do
        echo "[2/3] Running test_async_present (LIFT_EXPERIMENT_ASYNC_PRESENT=$async_mode EARLY_FLIP=$early_mode)"
        gcc -std=gnu11 -O2 -Wall -Wextra -Wno-unused-parameter -pthread \
            -DLIFT_SYNC_CHECKS -DLIFT_VIDEOOUT_TEST \
            -DLIFT_EXPERIMENT_ASYNC_PRESENT="$async_mode" \
            -DLIFT_EXPERIMENT_ASYNC_EARLY_FLIP="$early_mode" \
            "${INC[@]}" \
            "$STAGE/src/runtime/switch/test/test_async_present.c" \
            "$STAGE/src/runtime/switch/source/lift_async_present.c" \
            "$STAGE/src/runtime/switch/source/lift_videoout.c" \
            "$STAGE/src/runtime/switch/source/lift_sync.c" \
            -o "$STAGE/build/test_async_present_${async_mode}_early${early_mode}"
        timeout 15s "$STAGE/build/test_async_present_${async_mode}_early${early_mode}"
    done
done

echo "[3/3] AArch64 object compile check on modified Switch TUs (no NRO)"
CC_ARM="/opt/devkitpro/devkitA64/bin/aarch64-none-elf-gcc"
CXX_ARM="/opt/devkitpro/devkitA64/bin/aarch64-none-elf-g++"
ARM_COMMON=(
    -O2 -g -ffunction-sections -fdata-sections -mcpu=cortex-a78c+crypto -mtp=soft -fPIE
    -mno-outline-atomics -D__SWITCH__ -D__SWITCH2__ -DLIFT_NOLOG -DME1_FAST_HLE=1
    -DME1_NRO_FILELIST -DLIFT_STOP=0 -DLIFT_FAULT=0 -DLIFT_NAME=133-savedata-names-ME1
    -DLIFT_TRACE_FULL=0 -DLIFT_TRACE_RING=0 -DME1_AUDIO -DLIFT_NATIVE_2CORE -DLIFT_SYNC_CHECKS
    -DLIFT_T73_SIX_CORE -DLIFT_YIELD_QUOTA=4096 -DLIFT_GFX=1 -DLIFT_VIDEOCORE
    -I"$STAGE/src/runtime/switch/frozen_aux/codex-imports/final"
    -I"$STAGE/src/runtime/switch/frozen_aux/pd3-gen"
    -I"$STAGE/src/runtime/switch/frozen_aux/lift-gen"
    -I"$STAGE/src/third_party/shadps4_shader/include"
    -I"$STAGE/src/runtime/switch/source"
    -I"$STAGE/src/runtime/switch/profiler"
    -I"$STAGE/src/runtime/bare"
    -I"$STAGE/src/renderer/switch_videocore/diagnostics"
    -I"$STAGE/src/renderer/replay"
    -I"$STAGE/src/renderer/base133/layers/00"
    -I"$STAGE/src/renderer/base133/layers/01"
    -I"$STAGE/src/renderer/base133/layers/02"
    -I"$STAGE/src/renderer/base133/layers/03"
    -I"$STAGE/src/renderer/base133/layers/04"
    -I"$STAGE/src/renderer/base133/layers/05"
    -I"$STAGE/src/renderer/base133/layers/06"
    -I"$STAGE/src/renderer/base133/layers/07"
    -I"$STAGE/src/renderer/base133/layers/08"
    -I"$STAGE/src/renderer/base133/layers/09"
    -I"$STAGE/src/renderer/base133/layers/10"
    -I"$STAGE/src/renderer/base133/layers/11"
    -I"$STAGE/src/renderer/base133/layers/12"
    -I"$STAGE/src/renderer/base133/layers/13"
    -I"$STAGE/src/renderer/base133/base"
    -I"$STAGE/src/runtime/switch/savedata"
    -I"$STAGE/src/runtime/switch/frozen_aux/calibration"
    -I"$STAGE/src/runtime/bare/gnm"
    -I/opt/devkitpro/libounce/include
    -I/opt/devkitpro/libnx/include
    -I/opt/devkitpro/portlibs/switch2/include
)

"$CC_ARM" "${ARM_COMMON[@]}" -DLIFT_EXPERIMENT_ASYNC_PRESENT=0 -std=gnu11 -Wall -Wextra -c "$STAGE/src/runtime/switch/source/lift_async_present.c" -o "$STAGE/build/lift_async_present_off.o"
"$CC_ARM" "${ARM_COMMON[@]}" -DLIFT_EXPERIMENT_ASYNC_PRESENT=1 -std=gnu11 -Wall -Wextra -c "$STAGE/src/runtime/switch/source/lift_async_present.c" -o "$STAGE/build/lift_async_present_on.o"
"$CC_ARM" "${ARM_COMMON[@]}" -DLIFT_EXPERIMENT_ASYNC_PRESENT=0 -std=gnu11 -Wall -Wextra -c "$STAGE/src/runtime/switch/source/lift_videoout.c" -o "$STAGE/build/lift_videoout.o"
"$CC_ARM" "${ARM_COMMON[@]}" -DLIFT_EXPERIMENT_ASYNC_PRESENT=0 -std=gnu11 -Wall -Wextra -c "$STAGE/src/runtime/switch/source/sw_libc_shims125.c" -o "$STAGE/build/sw_libc_shims125.o"
"$CC_ARM" "${ARM_COMMON[@]}" -DLIFT_EXPERIMENT_ASYNC_PRESENT=0 -std=gnu11 -Wall -Wextra -c "$STAGE/src/runtime/switch/source/lift_videocore_stubs.c" -o "$STAGE/build/lift_videocore_stubs.o"

# Compile backend.cpp as object check using config.json flags (noncorpus headers before devkitpro portlibs)
"$CXX_ARM" -O2 -g -ffunction-sections -fdata-sections -mcpu=cortex-a78c+crypto -mtp=soft -fPIE \
    -mno-outline-atomics -D__SWITCH__ -D__SWITCH2__ -DLIFT_T73_SIX_CORE -DLIFT_SYNC_CHECKS \
    -std=gnu++23 -DNDEBUG -DFMT_HEADER_ONLY -DSPDLOG_HEADER_ONLY \
    -DVULKAN_HPP_ENABLE_DYNAMIC_LOADER_TOOL=0 -DFMT_USE_NONTYPE_TEMPLATE_ARGS=0 \
    -DME1_HOST_IMPORT_BUFFERS=1 -DT292_BUFFER_GC=1 -DT292_BUDGET_MIB=0 \
    -DT3367_BLACKBOX_GUARD=1 -DT577_ENABLE=1 -DXBYAK_DONT_USE_MMAP -Wno-attributes \
    -DLIFT_EXPERIMENT_ASYNC_PRESENT=0 \
    -I"$STAGE/src/renderer/base133/layers/00" \
    -I"$STAGE/src/renderer/base133/layers/01" \
    -I"$STAGE/src/renderer/base133/layers/02" \
    -I"$STAGE/src/renderer/base133/layers/03" \
    -I"$STAGE/src/renderer/base133/layers/04" \
    -I"$STAGE/src/renderer/base133/layers/05" \
    -I"$STAGE/src/renderer/base133/layers/06" \
    -I"$STAGE/src/renderer/base133/layers/07" \
    -I"$STAGE/src/renderer/base133/layers/08" \
    -I"$STAGE/src/renderer/base133/layers/09" \
    -I"$STAGE/src/renderer/base133/layers/10" \
    -I"$STAGE/src/renderer/base133/layers/11" \
    -I"$STAGE/src/renderer/base133/layers/12" \
    -I"$STAGE/src/renderer/base133/layers/13" \
    -I"$STAGE/src/renderer/base133/base" \
    -I"$STAGE/src/renderer/base133/base/video_core" \
    -I"$STAGE/src/runtime/switch/source" \
    -I"$STAGE/src/renderer/switch_videocore/diagnostics" \
    -I"$STAGE/src/third_party/shadps4_shader/include" \
    -I"$STAGE/src/third_party/noncorpus/spdlog/include" \
    -I"$STAGE/src/third_party/noncorpus/fmt/include" \
    -I"$STAGE/src/third_party/noncorpus/headers/magic_enum/include" \
    -I"$STAGE/src/third_party/noncorpus/headers/robin-map/include" \
    -I"$STAGE/src/third_party/noncorpus/headers/tracy/public" \
    -I"$STAGE/src/third_party/noncorpus/headers/half/include" \
    -I"$STAGE/src/third_party/noncorpus/headers/ext-boost/libs/align/include" \
    -I"$STAGE/src/third_party/noncorpus/headers/ext-boost/libs/range/include" \
    -I"$STAGE/src/third_party/noncorpus/headers/ext-boost/libs/optional/include" \
    -I"$STAGE/src/third_party/noncorpus/headers/ext-boost/libs/utility/include" \
    -I"$STAGE/src/third_party/noncorpus/headers/ext-boost/libs/tuple/include" \
    -I"$STAGE/src/third_party/noncorpus/headers/ext-boost/libs/iterator/include" \
    -I"$STAGE/src/third_party/noncorpus/headers/ext-boost" \
    -I"$STAGE/src/third_party/noncorpus/headers/vma/include" \
    -I"$STAGE/src/third_party/noncorpus/sirit/include" \
    -I"$STAGE/src/third_party/noncorpus/sirit/externals/SPIRV-Headers/include" \
    -I"$STAGE/src/third_party/noncorpus/headers/vulkan-headers/include" \
    -I"$STAGE/src/third_party/noncorpus/headers/xxhash" \
    -I"$STAGE/src/third_party/noncorpus/glslang" \
    -I"$STAGE/src/third_party/noncorpus/generated/include" \
    -I"$STAGE/src/third_party/noncorpus/generated/glslang-build" \
    -I"$STAGE/src/third_party/noncorpus/miniz" \
    -I/opt/devkitpro/libounce/include \
    -I/opt/devkitpro/libnx/include \
    -I/opt/devkitpro/portlibs/switch2/include \
    -include "$STAGE/src/renderer/base133/layers/02/t8_guest_memory.h" \
    -c "$STAGE/src/renderer/base133/layers/01/backend.cpp" -o "$STAGE/build/backend.o"

echo "PASS all T3969 unit tests & AArch64 object builds"
