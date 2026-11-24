#!/bin/bash
set -euo pipefail
root=$(cd "$(dirname "$0")/../.." && pwd); out=${1:?output directory};mkdir -p "$out";cd "$root"
flags=(-static -O2 -pthread -DLIFT_SYNC_CHECKS -DLIFT_VIDEOCORE -I runtime/switch/source)
aarch64-linux-gnu-gcc "${flags[@]}" tests/e2_videocore_bridge/test_filter.c -o "$out/filter"
aarch64-linux-gnu-gcc "${flags[@]}" tests/e2_videocore_bridge/test_sync.c runtime/switch/source/lift_videocore_bridge.c runtime/switch/source/lift_render_job.c runtime/switch/source/lift_sync.c -o "$out/sync"
aarch64-linux-gnu-gcc "${flags[@]}" -DLIFT_VIDEOOUT_TEST runtime/switch/test/test_videoout.c runtime/switch/source/lift_videoout.c tests/e2_videocore_bridge/test_videoout_mock.c runtime/switch/source/lift_sync.c -o "$out/videoout"
for test in filter sync videoout;do
 if pgrep -x qemu-aarch64-st >/dev/null;then echo QEMU_BUSY >&2;exit 2;fi
 timeout 30s qemu-aarch64-static "$out/$test" >"$out/$test.log" 2>&1
 cat "$out/$test.log"
done
grep -q 'LIFT_VC_REGISTER start=0 count=2 rc=-7' "$out/videoout.log"
export DEVKITPRO=/opt/devkitpro; source "$DEVKITPRO/devkita64.sh"
rule=$'e2_print_memtrace:\n\t@printf "%s\\n" "$(MEMTRACE)"'
test "$(make -s -f runtime/switch/Makefile.runtime-lift GFX=1 GFX_BACKEND=videocore --eval "$rule" e2_print_memtrace)" = 0
test "$(make -s -f runtime/switch/Makefile.runtime-lift GFX=1 GFX_BACKEND=videocore MEMTRACE=1 --eval "$rule" e2_print_memtrace)" = 1
test "$(make -s -f runtime/switch/Makefile.runtime-lift GFX=1 GFX_BACKEND=replay --eval "$rule" e2_print_memtrace)" = 1
python3 -c 'from pathlib import Path;s=Path("runtime/switch/source/runtime_lift.c").read_text();s=s[s.index("mark(\"LIFT_TRACE_TAIL_END\")"):];assert s.index("lift_vc_bridge_stop()")<s.index("lift_log_flush()")<s.index("return 0;")'
echo VC_REQUIREMENTS_PASS
