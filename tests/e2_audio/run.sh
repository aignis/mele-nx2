#!/bin/bash
set -euo pipefail
root=$(cd "$(dirname "$0")/../.." && pwd)
tmp=$(mktemp -d); trap 'rm -rf "$tmp"' EXIT
c++ -std=c++20 -O2 -fno-exceptions -I"$root/runtime/switch/source" -c "$root/runtime/switch/source/lift_audio3d.cpp" -o "$tmp/audio3d.o"
cc -std=gnu11 -O2 -I"$root/runtime/switch/source" -c "$root/runtime/switch/source/lift_rumble.c" -o "$tmp/rumble.o"
cc -std=c11 -O2 -Wall -Wextra -pthread -I"$root/runtime/switch/source" "$root/tests/e2_audio/test_core.c" "$root/runtime/switch/source/lift_audio_core.c" -o "$tmp/test"
timeout 10s "$tmp/test"
cc -std=gnu11 -O2 -DME1_AUDIO -DME1_IO_NO_MAILBOX -ffunction-sections -fdata-sections -I"$root/runtime/switch/source" "$root/tests/e2_audio/test_hle.c" "$root/runtime/switch/source/lift_hle_io.c" "$root/runtime/switch/source/lift_audio_core.c" "$root/runtime/switch/source/lift_audio_diag.c" -Wl,--gc-sections "$tmp/audio3d.o" "$tmp/rumble.o" -lstdc++ -pthread -o "$tmp/hle"
"$tmp/hle"
export DEVKITPRO=/opt/devkitpro
mkdir -p "$tmp/build-runtime-lift-gfx"
rule=$'print_audio_config:\n\t@printf "%s\\n%s\\n" "$(OFILES)" "$(CFLAGS)"'
for enabled in 0 1; do
 output=$(make -s -C "$tmp/build-runtime-lift-gfx" -f "$root/runtime/switch/Makefile.runtime-lift" GFX=1 GFX_BACKEND=videocore ME1_AUDIO="$enabled" --eval "$rule" print_audio_config)
 if [[ $enabled == 1 ]]; then [[ $output == *lift_audio_sw2.o* && $output == *lift_audio_core.o* && $output == *-DME1_AUDIO* ]];
 else [[ $output != *lift_audio_sw2.o* && $output != *lift_audio_core.o* && $output != *-DME1_AUDIO* ]]; fi
done
echo AUDIO_CONFIG_PASS
# test_worker.c supplies the host affinity double; do not also link lift_2c0.c.
cc -std=gnu11 -O2 -Wall -Wextra -Werror -pthread -DLIFT_AUDIO_TEST -I"$root/tests/e2_audio/include" -I"$root/runtime/switch/source" "$root/tests/e2_audio/test_worker.c" "$root/runtime/switch/source/lift_audio_sw2.c" "$root/runtime/switch/source/lift_audio_core.c" "$root/runtime/switch/source/lift_audio_diag.c" -o "$tmp/worker"
timeout 10s "$tmp/worker"
AUDIO_BURST=1 timeout 10s "$tmp/worker"
AUDIO_FAIL=1 timeout 10s "$tmp/worker"
AUDIO_STOP_BLOCKED=1 timeout 10s "$tmp/worker"
