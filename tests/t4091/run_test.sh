#!/usr/bin/env bash
# T4091: per-request early-notify flag. Host regression for the two-in-flight
# case plus an AArch64 object check that the experiment-OFF object is unchanged.
set -euo pipefail

REPO_DIR="${1:?usage: run_test.sh <repo-worktree>}"
# Baseline commit/source for the OFF-object check. When run from WSL against a
# linked Windows worktree, .git cannot be resolved; pass the common git dir and
# the base commit explicitly (BASE_REV + COMMON_GIT env).
BASE_REV="${BASE_REV:-HEAD}"
COMMON_GIT="${COMMON_GIT:-}"
STAGE="/home/icasula/t4091-test"

rm -rf "$STAGE"
mkdir -p "$STAGE/src/runtime/switch/source" \
         "$STAGE/src/runtime/switch/test" \
         "$STAGE/src/runtime/switch/profiler" \
         "$STAGE/src/runtime/switch/savedata" \
         "$STAGE/src/runtime/switch/frozen_aux" \
         "$STAGE/src/runtime/bare" \
         "$STAGE/baseline" \
         "$STAGE/build"

for d in source test profiler savedata frozen_aux; do
    cp -r "$REPO_DIR/runtime/switch/$d/." "$STAGE/src/runtime/switch/$d/"
done
cp -r "$REPO_DIR/runtime/bare/." "$STAGE/src/runtime/bare/"
# Baseline (pre-change) sources from the commit this branch starts on.
if [ -n "$COMMON_GIT" ]; then
    GIT_BASE=(git --git-dir="$COMMON_GIT")
else
    GIT_BASE=(git -C "$REPO_DIR")
fi
"${GIT_BASE[@]}" show "$BASE_REV:runtime/switch/source/lift_videoout.c" > "$STAGE/baseline/lift_videoout.c"
"${GIT_BASE[@]}" show "$BASE_REV:runtime/switch/source/lift_async_present.h" > "$STAGE/baseline/lift_async_present.h"

INC=(
    -I"$STAGE/src/runtime/switch/source"
    -I"$STAGE/src/runtime/switch/profiler"
    -I"$STAGE/src/runtime/switch/savedata"
    -I"$STAGE/src/runtime/bare"
    -I"$STAGE/src/runtime/switch/frozen_aux/codex-imports/final"
    -I"$STAGE/src/runtime/switch/frozen_aux/pd3-gen"
    -I"$STAGE/src/runtime/switch/frozen_aux/lift-gen"
)

echo "[1/3] Host test_async_present: ASYNC_PRESENT=1 x EARLY_FLIP=0/1, ASYNC_PRESENT=0"
for combo in "1 0" "1 1" "0 0"; do
    set -- $combo; async_mode=$1; early=$2
    echo "  ASYNC_PRESENT=$async_mode EARLY_FLIP=$early"
    gcc -std=gnu11 -O2 -Wall -Wextra -Wno-unused-parameter -Wno-missing-field-initializers -pthread \
        -DLIFT_SYNC_CHECKS -DLIFT_VIDEOOUT_TEST \
        -DLIFT_EXPERIMENT_ASYNC_PRESENT="$async_mode" \
        -DLIFT_EXPERIMENT_ASYNC_EARLY_FLIP="$early" \
        "${INC[@]}" \
        "$STAGE/src/runtime/switch/test/test_async_present.c" \
        "$STAGE/src/runtime/switch/source/lift_async_present.c" \
        "$STAGE/src/runtime/switch/source/lift_videoout.c" \
        "$STAGE/src/runtime/switch/source/lift_sync.c" \
        -o "$STAGE/build/test_async_present_${async_mode}_${early}"
    "$STAGE/build/test_async_present_${async_mode}_${early}"
done

echo "[2/3] AArch64 object check: EARLY_FLIP=0 object must match the base commit"
CC_ARM="/opt/devkitpro/devkitA64/bin/aarch64-none-elf-gcc"
ARM_COMMON=(
    -O2 -g -ffunction-sections -fdata-sections -mcpu=cortex-a78c+crypto -mtp=soft -fPIE
    -mno-outline-atomics -D__SWITCH__ -D__SWITCH2__ -DLIFT_NOLOG -DME1_FAST_HLE=1
    -DME1_NRO_FILELIST -DLIFT_STOP=0 -DLIFT_FAULT=0 -DLIFT_NAME=133-savedata-names-ME1
    -DLIFT_TRACE_FULL=0 -DLIFT_TRACE_RING=0 -DME1_AUDIO -DLIFT_NATIVE_2CORE -DLIFT_SYNC_CHECKS
    -DLIFT_T73_SIX_CORE -DLIFT_YIELD_QUOTA=4096 -DLIFT_GFX=1 -DLIFT_VIDEOCORE
    -I"$STAGE/src/third_party/shadps4_shader/include"
    -I"$STAGE/src/runtime/switch/source"
    -I"$STAGE/src/runtime/switch/profiler"
    -I"$STAGE/src/runtime/switch/savedata"
    -I"$STAGE/src/runtime/bare"
    -I"$STAGE/src/runtime/switch/frozen_aux/codex-imports/final"
    -I"$STAGE/src/runtime/switch/frozen_aux/pd3-gen"
    -I"$STAGE/src/runtime/switch/frozen_aux/lift-gen"
    -I"$STAGE/src/runtime/switch/frozen_aux/calibration"
    -I/opt/devkitpro/libounce/include
    -I/opt/devkitpro/libnx/include
    -I/opt/devkitpro/portlibs/switch2/include
)
"$CC_ARM" -I"$STAGE/baseline" -I"$STAGE/src/runtime/switch/source" "${ARM_COMMON[@]}" -DLIFT_EXPERIMENT_ASYNC_PRESENT=0 -DLIFT_EXPERIMENT_ASYNC_EARLY_FLIP=0 -std=gnu11 \
    -c "$STAGE/baseline/lift_videoout.c" -o "$STAGE/build/lift_videoout_base_off.o"
"$CC_ARM" "${ARM_COMMON[@]}" -DLIFT_EXPERIMENT_ASYNC_PRESENT=0 -DLIFT_EXPERIMENT_ASYNC_EARLY_FLIP=0 -std=gnu11 \
    -c "$STAGE/src/runtime/switch/source/lift_videoout.c" -o "$STAGE/build/lift_videoout_new_off.o"
"$CC_ARM" "${ARM_COMMON[@]}" -DLIFT_EXPERIMENT_ASYNC_EARLY_FLIP=1 -std=gnu11 \
    -c "$STAGE/src/runtime/switch/source/lift_videoout.c" -o "$STAGE/build/lift_videoout_new_on.o"

echo "[3/3] Object comparison"
OBJCOPY="/opt/devkitpro/devkitA64/bin/aarch64-none-elf-objcopy"
"$OBJCOPY" --strip-debug "$STAGE/build/lift_videoout_base_off.o" "$STAGE/build/base_off.stripped.o"
"$OBJCOPY" --strip-debug "$STAGE/build/lift_videoout_new_off.o" "$STAGE/build/new_off.stripped.o"
sha256sum "$STAGE/build/lift_videoout_base_off.o" "$STAGE/build/lift_videoout_new_off.o" \
          "$STAGE/build/lift_videoout_new_on.o"
if cmp -s "$STAGE/build/base_off.stripped.o" "$STAGE/build/new_off.stripped.o"; then
    echo "PASS OFF object identical to base commit (debug stripped: code/sections)"
else
    echo "FAIL OFF object differs from base commit"; exit 1
fi
echo "PASS t4091"
