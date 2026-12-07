#!/usr/bin/env bash
set -euo pipefail

REPO_DIR="${1:-/mnt/v/masseffect/me1-sw2/.relevo/worktrees/t3942-diag-main-cpu}"
STAGE="/home/icasula/t3942-test"
CC_ARM="/opt/devkitpro/devkitA64/bin/aarch64-none-elf-gcc"
NM_ARM="/opt/devkitpro/devkitA64/bin/aarch64-none-elf-nm"

rm -rf "$STAGE"
mkdir -p "$STAGE/src/runtime/switch/source/selected/t3670/runtime_lift" \
         "$STAGE/src/runtime/switch/source/selected/t3670/lift_overlay" \
         "$STAGE/src/runtime/switch/source/selected/t3670/lift_capture_context" \
         "$STAGE/src/runtime/switch/source/selected/t3670/lift_capture_exit" \
         "$STAGE/src/runtime/switch/source/selected/t3670/lift_off_bench" \
         "$STAGE/src/runtime/switch/profiler" \
         "$STAGE/src/runtime/switch/savedata" \
         "$STAGE/src/runtime/bare" \
         "$STAGE/src/renderer/switch_videocore/diagnostics" \
         "$STAGE/src/renderer/base133/base" \
         "$STAGE/src/tests" \
         "$STAGE/build"

# Stage headers & tested runtime sources into ext4 /home (never pass -I over /mnt/v).
cp -r "$REPO_DIR/runtime/switch/source/." "$STAGE/src/runtime/switch/source/"
cp -r "$REPO_DIR/runtime/switch/profiler/." "$STAGE/src/runtime/switch/profiler/"
cp -r "$REPO_DIR/runtime/switch/savedata/." "$STAGE/src/runtime/switch/savedata/"
cp -r "$REPO_DIR/runtime/switch/frozen_aux" "$STAGE/src/runtime/switch/frozen_aux"
cp -r "$REPO_DIR/runtime/bare/." "$STAGE/src/runtime/bare/"
cp -r "$REPO_DIR/renderer/switch_videocore/diagnostics/." "$STAGE/src/renderer/switch_videocore/diagnostics/"
if [ -d "$REPO_DIR/renderer/replay" ]; then
    mkdir -p "$STAGE/src/renderer/replay"
    cp -r "$REPO_DIR/renderer/replay/." "$STAGE/src/renderer/replay/"
fi
mkdir -p "$STAGE/src/renderer/base133/layers"
cp -r "$REPO_DIR/renderer/base133/layers/." "$STAGE/src/renderer/base133/layers/"
cp -r "$REPO_DIR/renderer/base133/base/." "$STAGE/src/renderer/base133/base/"
if [ -d "$REPO_DIR/third_party/shadps4_shader/include" ]; then
    mkdir -p "$STAGE/src/third_party/shadps4_shader/include"
    cp -r "$REPO_DIR/third_party/shadps4_shader/include/." "$STAGE/src/third_party/shadps4_shader/include/"
fi
cp "$REPO_DIR/tests/t3942/test_diag_main_cpu_off.c" "$STAGE/src/tests/"
cp "$REPO_DIR/tests/t3942/test_diag_main_cpu.c" "$STAGE/src/tests/"

INC="-I$STAGE/src/runtime/switch/source"

echo "[1/4] Host test: OFF by default (zero -DLIFT_DIAG_MAIN_CPU, zero heap)"
gcc -std=gnu11 -O2 -Wall -Wextra -Werror $INC \
    "$STAGE/src/tests/test_diag_main_cpu_off.c" \
    -Wl,--wrap=malloc,--wrap=calloc,--wrap=realloc,--wrap=free \
    -o "$STAGE/build/test_off"
rm -f "$STAGE/build/off-diag.json"
"$STAGE/build/test_off" "$STAGE/build/off-diag.json"

echo "[2/4] Host test: ON mode (classify, tramo=1 reset, worker filter, nested, indirect, top16, JSON)"
gcc -std=gnu11 -O2 -Wall -Wextra -Werror $INC \
    "$STAGE/src/tests/test_diag_main_cpu.c" \
    -Wl,--wrap=malloc,--wrap=calloc,--wrap=realloc,--wrap=free -lpthread \
    -o "$STAGE/build/test_on"
rm -f "$STAGE/build/diag-main-cpu.json"
"$STAGE/build/test_on" "$STAGE/build/diag-main-cpu.json"

python3 - "$STAGE/build/diag-main-cpu.json" << 'PY'
import json, sys
p = sys.argv[1]
d = json.loads(open(p).read())
assert d["schema"] == 1
assert d["tramo"] == 1
assert d["cntfrq_hz"] == 1000000
assert d["window_ticks"] == 10000, d["window_ticks"]
assert abs(d["window_ms"] - 10.0) < 1e-6
assert d["hle_total_calls"] == 215, d["hle_total_calls"]
assert d["hle_total_ticks"] == 2410, d["hle_total_ticks"]
sub = d["subsystems"]
assert sub["gnm_submit"] == {"calls": 1, "ticks": 1200, "ns": 1200000, "ms": 1.2}
assert sub["sync_threads"] == {"calls": 1, "ticks": 400, "ns": 400000, "ms": 0.4}
assert sub["memory"] == {"calls": 1, "ticks": 300, "ns": 300000, "ms": 0.3}
assert sub["audio_pad_fs"] == {"calls": 1, "ticks": 200, "ns": 200000, "ms": 0.2}
assert sub["rest"] == {"calls": 211, "ticks": 310, "ns": 310000, "ms": 0.31}
assert sum(v["ticks"] for v in sub.values()) == d["hle_total_ticks"]
ind = d["indirect"]
assert ind["calls"] == 1024
assert ind["sample_stride"] == 256
assert ind["sampled_calls"] == 4
assert ind["sampled_ticks"] == 8
assert ind["est_ticks"] == 2048
assert d["guest_residual"]["ticks"] == 10000 - 2410 - 2048
top_hle = d["top_hle"]
assert len(top_hle) == 16
assert top_hle[0]["name"] == "sceNpExtraFn_19" and top_hle[0]["calls"] == 20
assert all(top_hle[i]["calls"] >= top_hle[i+1]["calls"] for i in range(15))
top_ind = d["top_indirect"]
assert len(top_ind) == 3
assert top_ind[0]["block"] == "0x500000" and top_ind[0]["sampled_hits"] == 2 and top_ind[0]["est_calls"] == 512
print("PASS JSON validation:", len(top_hle), "top_hle,", len(top_ind), "top_indirect")
PY

echo "[3/4] AArch64 object compile check (OFF & ON) on touched Switch runtime TUs (no NRO)"
ARM_FLAGS=(
    -O2 -g -ffunction-sections -fdata-sections -mcpu=cortex-a78c+crypto -mtp=soft -fPIE
    -mno-outline-atomics -D__SWITCH__ -D__SWITCH2__ -DLIFT_NOLOG -DME1_FAST_HLE=1
    -DME1_NRO_FILELIST -DLIFT_STOP=0 -DLIFT_FAULT=0 -DLIFT_NAME=133-savedata-names-ME1
    -DLIFT_TRACE_FULL=0 -DLIFT_TRACE_RING=0 -DME1_AUDIO -DLIFT_NATIVE_2CORE -DLIFT_SYNC_CHECKS
    -DLIFT_T73_SIX_CORE -DLIFT_YIELD_QUOTA=4096 -DLIFT_GFX=1 -DLIFT_VIDEOCORE
    -DLIFT_EXPERIMENT_ASYNC_PRESENT=0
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

TUS=(lift_dispatch.c lift_nro_io.c lift_session.c sw_trampoline.S)
for mode in off on; do
    extra=()
    if [ "$mode" = "on" ]; then
        extra=(-DLIFT_DIAG_MAIN_CPU=1)
    fi
    for tu in "${TUS[@]}"; do
        cstd=()
        if [[ "$tu" == *.c ]]; then cstd=(-std=gnu11 -Wall -Wextra); fi
        obj="$STAGE/build/${tu}.${mode}.o"
        "$CC_ARM" "${ARM_FLAGS[@]}" "${cstd[@]}" "${extra[@]}" -c "$STAGE/src/runtime/switch/source/$tu" -o "$obj"
        if [ "$mode" = "off" ]; then
            if "$NM_ARM" "$obj" | grep -q "lift_diag_main_cpu"; then
                echo "ERROR: OFF mode leaked lift_diag_main_cpu symbol in $tu"
                exit 1
            fi
        fi
    done
done
"$NM_ARM" -u "$STAGE/build/sw_trampoline.S.on.o" | grep -q "lift_diag_main_cpu_fast_hle"
"$NM_ARM" --defined-only "$STAGE/build/lift_dispatch.c.on.o" | grep -q "lift_diag_main_cpu_fast_hle"
"$NM_ARM" --defined-only "$STAGE/build/lift_dispatch.c.on.o" | grep -q "lift_diag_main_cpu_dump"
echo "PASS AArch64 OFF (zero symbols) and ON (all hooks linked cleanly)"

echo "[4/4] Python build scripts syntax & option check"
python3 -m py_compile "$REPO_DIR/build/build_nro.py" "$REPO_DIR/build/noncorpus/configure.py"
python3 - "$REPO_DIR" << 'PY'
import importlib.util, sys
from pathlib import Path
repo = Path(sys.argv[1])
spec = importlib.util.spec_from_file_location("build_nro", repo / "build/build_nro.py")
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)
assert mod.parse_variants("control,async") == ["control", "async"]
assert mod.parse_variants("diag-main-cpu") == ["diag-main-cpu"]
print("PASS build scripts check")
PY
