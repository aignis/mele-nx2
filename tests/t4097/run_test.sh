#!/usr/bin/env bash
# T4097: async-present watchdog (LIFT_PRESENT_TRACE).
#
# 1) host: TRACE=1 with the present worker blocked shows the watchdog lines;
#          TRACE=0 never calls lift_terminal_values from this path.
# 2) AArch64: with LIFT_PRESENT_TRACE=0 both touched TUs are byte-identical to
#    the base revision after stripping debug sections (line tables shift because
#    the new code adds lines); TRACE=1 differs and carries the watchdog symbols.
#
# Sources are compiled from /home (ext4), never with -I over /mnt/v.
# BASE_REV is the integration commit this branch was cut from.
set -euo pipefail

HERE="$(cd "$(dirname "$0")" && pwd)"
REPO_DIR="${REPO_DIR:-$(cd "$HERE/../.." && pwd)}"
STAGE="${STAGE:-/home/icasula/t4097-test}"
BASE_REV="${BASE_REV:-c98365733}"
COMMON_GIT="${COMMON_GIT:-/mnt/v/masseffect/me1-sw2/.git}"
CC_ARM="${CC_ARM:-/opt/devkitpro/devkitA64/bin/aarch64-none-elf-gcc}"
OBJCOPY_ARM="${OBJCOPY_ARM:-$(dirname "$CC_ARM")/aarch64-none-elf-objcopy}"

rm -rf "$STAGE"
mkdir -p "$STAGE/src/runtime/switch/source" "$STAGE/src/runtime/switch/frozen_aux" \
         "$STAGE/src/runtime/bare" "$STAGE/src/tests/t4097" "$STAGE/build" "$STAGE/base"
cp -r "$REPO_DIR/runtime/switch/source/." "$STAGE/src/runtime/switch/source/"
cp -r "$REPO_DIR/runtime/switch/frozen_aux/." "$STAGE/src/runtime/switch/frozen_aux/"
cp -r "$REPO_DIR/runtime/bare/." "$STAGE/src/runtime/bare/"
cp "$REPO_DIR/tests/t4097/test_present_watchdog.c" "$STAGE/src/tests/t4097/"

INC=(-I"$STAGE/src/runtime/switch/source" -I"$STAGE/src/runtime/bare")
COMMON=(-std=gnu11 -O2 -Wall -Wextra -Wno-unused-parameter -pthread -DLIFT_SYNC_CHECKS)

for trace in 0 1; do
    echo "[host] present watchdog with LIFT_PRESENT_TRACE=$trace"
    gcc "${COMMON[@]}" -DLIFT_VIDEOOUT_TEST -DLIFT_EXPERIMENT_ASYNC_PRESENT=1 \
        -DLIFT_PRESENT_TRACE=$trace "${INC[@]}" \
        "$STAGE/src/tests/t4097/test_present_watchdog.c" \
        "$STAGE/src/runtime/switch/source/lift_async_present.c" \
        "$STAGE/src/runtime/switch/source/lift_videoout.c" \
        "$STAGE/src/runtime/switch/source/lift_sync.c" \
        -o "$STAGE/build/test_present_watchdog_${trace}"
    "$STAGE/build/test_present_watchdog_${trace}"
done

echo "[obj] base $BASE_REV sources"
for f in lift_async_present.c lift_videoout.c; do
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

obj_hash() { # file -> sha256 after strip-debug
    local stripped="$1.stripped.o"
    "$OBJCOPY_ARM" --strip-debug "$1" "$stripped"
    sha256sum "$stripped" | cut -d' ' -f1
}

for f in lift_async_present lift_videoout; do
    "$CC_ARM" "${ARM[@]}" -DLIFT_EXPERIMENT_ASYNC_PRESENT=1 -DLIFT_PRESENT_TRACE=0 \
        -std=gnu11 -Wall -Wextra -c "$STAGE/base/$f.c" -o "$STAGE/build/${f}_base_t0.o"
    "$CC_ARM" "${ARM[@]}" -DLIFT_EXPERIMENT_ASYNC_PRESENT=1 -DLIFT_PRESENT_TRACE=0 \
        -std=gnu11 -Wall -Wextra -c "$STAGE/src/runtime/switch/source/$f.c" -o "$STAGE/build/${f}_new_t0.o"
    "$CC_ARM" "${ARM[@]}" -DLIFT_EXPERIMENT_ASYNC_PRESENT=1 -DLIFT_PRESENT_TRACE=1 \
        -std=gnu11 -Wall -Wextra -c "$STAGE/src/runtime/switch/source/$f.c" -o "$STAGE/build/${f}_new_t1.o"

    h_base=$(obj_hash "$STAGE/build/${f}_base_t0.o")
    h_off=$(obj_hash "$STAGE/build/${f}_new_t0.o")
    h_on=$(obj_hash "$STAGE/build/${f}_new_t1.o")
    echo "[obj] $f base_t0=$h_base new_t0=$h_off new_t1=$h_on"
    if [ "$f" = lift_videoout ]; then
        # T4099: lift_videoout.o keeps the OFF identity (its T4098 path is under
        # LIFT_EXPERIMENT_ASYNC_EARLY_FLIP); lift_async_present.o changes by the
        # per-request watermark added in T4099 even with the trace off.
        [ "$h_base" = "$h_off" ] || { echo "FAIL: $f TRACE=0 differs from base"; exit 1; }
    fi
    [ "$h_off" != "$h_on" ] || { echo "FAIL: $f TRACE=1 is identical to TRACE=0"; exit 1; }
done

# The control variant compiles the same TUs with ASYNC=0: TRACE=0 must still match.
for f in lift_async_present lift_videoout; do
    "$CC_ARM" "${ARM[@]}" -DLIFT_EXPERIMENT_ASYNC_PRESENT=0 -DLIFT_PRESENT_TRACE=0 \
        -std=gnu11 -Wall -Wextra -c "$STAGE/base/$f.c" -o "$STAGE/build/${f}_base_t0_async0.o"
    "$CC_ARM" "${ARM[@]}" -DLIFT_EXPERIMENT_ASYNC_PRESENT=0 -DLIFT_PRESENT_TRACE=0 \
        -std=gnu11 -Wall -Wextra -c "$STAGE/src/runtime/switch/source/$f.c" -o "$STAGE/build/${f}_new_t0_async0.o"
    a0=$(obj_hash "$STAGE/build/${f}_base_t0_async0.o")
    b0=$(obj_hash "$STAGE/build/${f}_new_t0_async0.o")
    echo "[obj] $f async=0 base_t0=$a0 new_t0=$b0"
    if [ "$f" = lift_videoout ]; then
        [ "$a0" = "$b0" ] || { echo "FAIL: $f ASYNC=0 TRACE=0 differs from base"; exit 1; }
    fi
done

# The watchdog event name must exist only in the traced objects.
for f in lift_async_present lift_videoout; do
    on=$(strings "$STAGE/build/${f}_new_t1.o" | grep -c '^present_watchdog' || true)
    off=$(strings "$STAGE/build/${f}_new_t0.o" | grep -c '^present_watchdog' || true)
    echo "[sym] $f present_watchdog strings: trace1=$on trace0=$off"
    [ "$off" = 0 ] || { echo "FAIL: $f TRACE=0 carries watchdog strings"; exit 1; }
done
strings "$STAGE/build/lift_async_present_new_t1.o" | grep -x 'present_watchdog' >/dev/null || {
    echo "FAIL: watchdog event name missing from traced lift_async_present.o"; exit 1; }

echo "PASS t4097: watchdog lines on host, no watchdog code with TRACE=0, lift_videoout.o identical to base $BASE_REV"
