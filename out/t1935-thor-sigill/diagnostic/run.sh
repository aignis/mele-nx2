#!/system/bin/sh
cd /data/local/tmp/me1-t1935-diagnostic-1796200268 || exit 1
exec > runner.log 2>&1
echo $$ > runner.pid
env -i PATH=/system/bin:/system/xbin ME1_ENTRY=0x80 ME1_GUEST_IMAGE=/data/local/tmp/me1-bank/guest_image.bin ME1_NATIVE_THREADS=1 ME1_YIELD_QUOTA=4096 ME1_HLE_LIMIT=0 ME1_STOP_AT_PLACEHOLDER=1 ME1_HEAP_ALLOC=1 ME1_RENDER_STATS=0 ME1_PAD_SCRIPT=0.3-0.8:0x4010+1.2-1.7:0x2040 /data/local/tmp/me1-t1935-diagnostic-1796200268/lift-host-thor133-diagnostic > startup.log 2>&1 &
guest_pid=$!
echo "$guest_pid" > guest.pid
( sleep 45; if kill -0 "$guest_pid" 2>/dev/null; then echo watchdog_timeout > stop-reason; kill -KILL "$guest_pid"; fi ) &
watchdog=$!
wait "$guest_pid"
rc=$?
echo "$rc" > returncode
kill "$watchdog" 2>/dev/null
test -f stop-reason || echo exited > stop-reason
touch runner.complete
