#!/bin/bash
set -euo pipefail
root=$(cd "$(dirname "$0")/../.." && pwd)
out="$root/out/t55"; mkdir -p "$out"
src="$root/runtime/switch/source"
flags=(-O2 -g -Wall -Wextra -Werror -ffunction-sections -fdata-sections -DME1_AUDIO -DME1_IO_NO_MAILBOX -I"$src")
g++ "${flags[@]}" -std=c++20 -fno-exceptions -c "$src/lift_audio3d.cpp" -o "$out/audio3d.o"
for n in lift_hle_io lift_audio_core lift_audio_diag lift_rumble; do
 gcc "${flags[@]}" -c "$src/$n.c" -o "$out/$n.o"
done
gcc "${flags[@]}" -c "$root/tests/t55_audio/test_hle.c" -o "$out/test.o"
g++ "$out/test.o" "$out/audio3d.o" "$out/lift_hle_io.o" "$out/lift_audio_core.o" "$out/lift_audio_diag.o" "$out/lift_rumble.o" -Wl,--gc-sections -pthread -o "$out/test"
timeout 15s "$out/test"

for n in lift_audio_sw2; do
 gcc "${flags[@]}" -DLIFT_AUDIO_TEST -I"$root/tests/e2_audio/include" -c "$src/$n.c" -o "$out/$n.o"
done
for n in console_probe test_device; do
 gcc "${flags[@]}" -DLIFT_AUDIO_TEST -I"$root/tests/e2_audio/include" -c "$root/tests/t55_audio/$n.c" -o "$out/$n.o"
done
g++ "$out/test_device.o" "$out/console_probe.o" "$out/audio3d.o" "$out/lift_hle_io.o" "$out/lift_audio_core.o" "$out/lift_audio_diag.o" "$out/lift_rumble.o" "$out/lift_audio_sw2.o" -Wl,--gc-sections -pthread -o "$out/device-test"
timeout 15s "$out/device-test"
AUDIO_FAIL=1 timeout 15s "$out/device-test"
