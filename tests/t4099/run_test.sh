#!/usr/bin/env bash
# T4099: publication-generation watermark for async present (T4098 fix).
#
# 1) host C++: T2004::Queue prefix with 4 batches and G in the middle, and the
#    directed case "a submit after the flip is not waited".
# 2) host C: vo_flip fixes wait_generation at admission (EARLY=1: per request,
#    later submits carry higher generations); EARLY=0 sends UINT64_MAX.
# 3) AArch64: the touched TUs compile; lift_videoout.o with EARLY_FLIP=0 stays
#    identical to the T4091 base (its T4098 path is compiled out). Other TUs
#    change by design (LiftRenderJob tail field / new entry points); hashes are
#    printed object by object.
#
# Sources compile from /home (ext4), never with -I over /mnt/v.
set -euo pipefail

HERE="$(cd "$(dirname "$0")" && pwd)"
REPO_DIR="${REPO_DIR:-$(cd "$HERE/../.." && pwd)}"
STAGE="${STAGE:-/home/icasula/t4099-test}"
BASE_REV="${BASE_REV:-8c7c8c528}"
COMMON_GIT="${COMMON_GIT:-/mnt/v/masseffect/me1-sw2/.git}"
CC_ARM="${CC_ARM:-/opt/devkitpro/devkitA64/bin/aarch64-none-elf-gcc}"
CXX_ARM="${CXX_ARM:-/opt/devkitpro/devkitA64/bin/aarch64-none-elf-g++}"
OBJCOPY_ARM="${OBJCOPY_ARM:-$(dirname "$CC_ARM")/aarch64-none-elf-objcopy}"

rm -rf "$STAGE"
mkdir -p "$STAGE/src/runtime/switch/source" "$STAGE/src/runtime/switch/frozen_aux" \
         "$STAGE/src/runtime/bare" "$STAGE/src/renderer/base133/layers/01" \
         "$STAGE/src/tests/t4099" "$STAGE/build" "$STAGE/base"
cp -r "$REPO_DIR/runtime/switch/source/." "$STAGE/src/runtime/switch/source/"
cp -r "$REPO_DIR/runtime/switch/frozen_aux/." "$STAGE/src/runtime/switch/frozen_aux/"
cp -r "$REPO_DIR/runtime/bare/." "$STAGE/src/runtime/bare/"
cp "$REPO_DIR/renderer/base133/layers/01/t2004_owned_submit.h" \
   "$REPO_DIR/renderer/base133/layers/01/t2736_hooks.h" \
   "$REPO_DIR/renderer/base133/layers/01/t3077_admission.h" \
   "$STAGE/src/renderer/base133/layers/01/"
cp "$REPO_DIR/tests/t4099/test_publication_prefix.cpp" "$REPO_DIR/tests/t4099/test_flip_watermark.c" \
   "$STAGE/src/tests/t4099/"

INC=(-I"$STAGE/src/runtime/switch/source" -I"$STAGE/src/runtime/bare")
COMMON=(-std=gnu11 -O2 -Wall -Wextra -Wno-unused-parameter -pthread -DLIFT_SYNC_CHECKS)

echo "[cpp] publication prefix (4 batches, watermark in the middle)"
g++ -std=gnu++20 -O2 -Wall -Wextra -I"$STAGE/src/renderer/base133/layers/01" -I"$STAGE/src/runtime/switch/source" \
    "$STAGE/src/tests/t4099/test_publication_prefix.cpp" \
    -o "$STAGE/build/test_publication_prefix"
timeout 15s "$STAGE/build/test_publication_prefix"

for early in 0 1; do
    echo "[host] flip watermark with LIFT_EXPERIMENT_ASYNC_EARLY_FLIP=$early"
    gcc "${COMMON[@]}" -DLIFT_VIDEOOUT_TEST -DLIFT_EXPERIMENT_ASYNC_PRESENT=1 \
        -DLIFT_EXPERIMENT_ASYNC_EARLY_FLIP=$early -DLIFT_PRESENT_TRACE=0 "${INC[@]}" \
        "$STAGE/src/tests/t4099/test_flip_watermark.c" \
        "$STAGE/src/runtime/switch/source/lift_async_present.c" \
        "$STAGE/src/runtime/switch/source/lift_videoout.c" \
        "$STAGE/src/runtime/switch/source/lift_sync.c" \
        -o "$STAGE/build/test_flip_watermark_${early}"
    timeout 15s "$STAGE/build/test_flip_watermark_${early}"
done

echo "[obj] base $BASE_REV sources"
for f in lift_async_present.c lift_videoout.c lift_render_job.c lift_videocore_bridge.c lift_videocore_stubs.c; do
    git -C "$COMMON_GIT" show "$BASE_REV:runtime/switch/source/$f" > "$STAGE/base/$f"
done

ARM=(-O2 -g -ffunction-sections -fdata-sections -mcpu=cortex-a78c+crypto -mtp=soft -fPIE
     -mno-outline-atomics -D__SWITCH__ -D__SWITCH2__ -DLIFT_NOLOG -DME1_FAST_HLE=1
     -DME1_NRO_FILELIST -DLIFT_STOP=0 -DLIFT_FAULT=0 -DLIFT_TRACE_FULL=0 -DLIFT_TRACE_RING=0
     -DME1_AUDIO -DLIFT_NATIVE_2CORE -DLIFT_SYNC_CHECKS -DLIFT_T73_SIX_CORE
     -DLIFT_YIELD_QUOTA=4096 -DLIFT_GFX=1 -DLIFT_VIDEOCORE
     -I"$STAGE/src/runtime/switch/frozen_aux/codex-imports/final"
     -I"$STAGE/src/runtime/switch/frozen_aux/pd3-gen"
     -I"$STAGE/src/runtime/switch/frozen_aux/lift-gen"
     -I"$STAGE/src/runtime/switch/frozen_aux/calibration"
     -I"$STAGE/src/runtime/switch/source"
     -I"$STAGE/src/runtime/bare"
     -I/opt/devkitpro/libounce/include
     -I/opt/devkitpro/libnx/include
     -I/opt/devkitpro/portlibs/switch2/include)

obj_hash() {
    local stripped="$1.stripped.o"
    "$OBJCOPY_ARM" --strip-debug "$1" "$stripped"
    sha256sum "$stripped" | cut -d' ' -f1
}

echo "[obj] changed TUs with EARLY_FLIP=0 (T4091 base vs this branch)"
for f in lift_async_present lift_videoout lift_render_job lift_videocore_bridge lift_videocore_stubs; do
    DEFS=(-DLIFT_EXPERIMENT_ASYNC_PRESENT=1 -DLIFT_EXPERIMENT_ASYNC_EARLY_FLIP=0 -DLIFT_PRESENT_TRACE=0)
    "$CC_ARM" "${ARM[@]}" "${DEFS[@]}" -std=gnu11 -Wall -Wextra -c "$STAGE/base/$f.c" -o "$STAGE/build/${f}_base.o"
    "$CC_ARM" "${ARM[@]}" "${DEFS[@]}" -std=gnu11 -Wall -Wextra -c "$STAGE/src/runtime/switch/source/$f.c" -o "$STAGE/build/${f}_new.o"
    hb=$(obj_hash "$STAGE/build/${f}_base.o")
    hn=$(obj_hash "$STAGE/build/${f}_new.o")
    if [ "$hb" = "$hn" ]; then state=identical; else state=changed; fi
    echo "[obj] $f $state base=$hb new=$hn"
    if [ "$f" = lift_videoout ]; then
        [ "$hb" = "$hn" ] || { echo "FAIL: lift_videoout.o OFF object changed"; exit 1; }
    fi
done

echo "[obj] EARLY_FLIP=1 compiles the admission watermark path"
"$CC_ARM" "${ARM[@]}" -DLIFT_EXPERIMENT_ASYNC_PRESENT=1 -DLIFT_EXPERIMENT_ASYNC_EARLY_FLIP=1 \
    -DLIFT_PRESENT_TRACE=0 -std=gnu11 -Wall -Wextra \
    -c "$STAGE/src/runtime/switch/source/lift_videoout.c" -o "$STAGE/build/lift_videoout_early1.o"
strings "$STAGE/build/lift_videoout_early1.o" >/dev/null   # object exists and is readable

echo "PASS t4099: prefix, per-request watermark and OFF lift_videoout.o identity"
