#!/usr/bin/env bash
set -euo pipefail

SRC_DIR="${1:?usage: run_test.sh <repo-root>}"
WORK="/tmp/t4347_test"
rm -rf "$WORK"
mkdir -p "$WORK/src" "$WORK/test"

cp \
  "$SRC_DIR/runtime/switch/source/lift_fast_libc.c" \
  "$SRC_DIR/runtime/switch/source/lift_videocore_invalidate.h" \
  "$SRC_DIR/runtime/switch/source/lift_videocore_abi.h" \
  "$SRC_DIR/runtime/switch/source/lift_sync_fast.h" \
  "$SRC_DIR/runtime/switch/source/lift_diag_main_cpu.h" \
  "$SRC_DIR/runtime/switch/source/lift_diag_main_cpu.inc" \
  "$WORK/src/"

cp \
  "$SRC_DIR/tests/t4347/diag_tu.c" \
  "$SRC_DIR/tests/t4347/test_memcpy_inval_hist.c" \
  "$WORK/test/"

CFLAGS="-std=gnu11 -O2 -Wall -Wextra -Werror -pthread -I$WORK/src"

# 1. Verify lift_fast_libc.c compiles cleanly with flags OFF and without LIFT_VIDEOCORE
gcc $CFLAGS -c "$WORK/src/lift_fast_libc.c" -o "$WORK/libc_default.o"

# 2. Build & run test binary with flags OFF (main_cpu diag ON, memcpy_hist/coalesce OFF)
gcc $CFLAGS -DLIFT_DIAG_MAIN_CPU=1 -Wno-unused-function -c "$WORK/test/diag_tu.c" -o "$WORK/diag_tu_off.o"
gcc $CFLAGS -DLIFT_DIAG_MAIN_CPU=1 -DLIFT_VC_INVAL_TLS_COALESCE=0 -DLIFT_DIAG_MEMCPY_HIST=0 -DLIFT_VIDEOCORE \
  "$WORK/src/lift_fast_libc.c" "$WORK/diag_tu_off.o" "$WORK/test/test_memcpy_inval_hist.c" \
  -o "$WORK/test_off"
"$WORK/test_off" "$WORK/diag_off.json"

# 3. Build & run test binary with flags ON
gcc $CFLAGS -DLIFT_DIAG_MAIN_CPU=1 -DLIFT_DIAG_MEMCPY_HIST=1 -Wno-unused-function -c "$WORK/test/diag_tu.c" -o "$WORK/diag_tu_on.o"
gcc $CFLAGS -DLIFT_DIAG_MAIN_CPU=1 -DLIFT_VC_INVAL_TLS_COALESCE=1 -DLIFT_DIAG_MEMCPY_HIST=1 -DLIFT_VIDEOCORE \
  "$WORK/src/lift_fast_libc.c" "$WORK/diag_tu_on.o" "$WORK/test/test_memcpy_inval_hist.c" \
  -o "$WORK/test_on"
"$WORK/test_on" "$WORK/diag_on.json"

python3 - "$WORK/diag_off.json" "$WORK/diag_on.json" <<'PY'
import json, sys

with open(sys.argv[1]) as f:
    off = json.load(f)
assert "memcpy_hist" not in off, "memcpy_hist should not be present when OFF"

with open(sys.argv[2]) as f:
    on = json.load(f)
mh = on["memcpy_hist"]
assert mh["present"] is True
assert mh["sample_stride"] == 64
assert mh["total_calls"] == 70, mh
assert mh["sampled_calls"] == 2, mh  # seq 0 and 64
assert mh["total_gpu_arena_calls"] == 35, mh
assert mh["copy_ticks"] > 0 and mh["inval_ticks"] > 0, mh

expected_ranges = ["<=16", "<=64", "<=256", "<=1024", "<=4096", ">4096"]
assert [b["range"] for b in mh["buckets"]] == expected_ranges
assert sum(b["calls"] for b in mh["buckets"]) == 70
assert sum(b["bytes"] for b in mh["buckets"]) == mh["total_bytes"]
assert sum(b["gpu_arena_calls"] for b in mh["buckets"]) == 35

top = mh["top_callers"]
assert len(top) == 8, len(top)
assert [c["calls"] for c in top] == [12, 11, 10, 9, 8, 7, 6, 5], top
print("T4347_ALL_CHECKS_PASSED", mh["total_calls"], mh["sampled_calls"], mh["copy_ticks"], mh["inval_ticks"])
PY
