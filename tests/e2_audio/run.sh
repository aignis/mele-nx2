#!/bin/bash
set -euo pipefail
root=$(cd "$(dirname "$0")/../.." && pwd)
tmp=$(mktemp -d); trap 'rm -rf "$tmp"' EXIT
cc -std=c11 -O2 -Wall -Wextra -pthread -I"$root/runtime/switch/source" "$root/tests/e2_audio/test_core.c" "$root/runtime/switch/source/lift_audio_core.c" -o "$tmp/test"
timeout 10s "$tmp/test"
cc -std=gnu11 -O2 -DME1_AUDIO -DME1_IO_NO_MAILBOX -ffunction-sections -fdata-sections -I"$root/runtime/switch/source" "$root/tests/e2_audio/test_hle.c" "$root/runtime/switch/source/lift_hle_io.c" "$root/runtime/switch/source/lift_audio_core.c" "$root/runtime/switch/source/lift_audio_diag.c" -Wl,--gc-sections -o "$tmp/hle"
"$tmp/hle"
cc -std=gnu11 -O2 -Wall -Wextra -pthread -DME1_AUDIO -DME1_IO_NO_MAILBOX -DLIFT_SYNC_CHECKS -ffunction-sections -fdata-sections -I"$root/runtime/switch/source" "$root/tests/e2_audio/test_hle_unlocked.c" "$root/runtime/switch/source/lift_hle_io.c" "$root/runtime/switch/source/lift_audio_core.c" "$root/runtime/switch/source/lift_audio_diag.c" -Wl,--gc-sections -o "$tmp/hle-unlocked"
timeout 10s "$tmp/hle-unlocked"
export DEVKITPRO=/opt/devkitpro
mkdir -p "$tmp/build-runtime-lift-gfx"
rule=$'print_audio_config:\n\t@printf "%s\\n%s\\n" "$(OFILES)" "$(CFLAGS)"'
for enabled in 0 1; do
 output=$(make -s -C "$tmp/build-runtime-lift-gfx" -f "$root/runtime/switch/Makefile.runtime-lift" GFX=1 GFX_BACKEND=videocore ME1_AUDIO="$enabled" --eval "$rule" print_audio_config)
 if [[ $enabled == 1 ]]; then [[ $output == *lift_audio_sw2.o* && $output == *lift_audio_core.o* && $output == *-DME1_AUDIO* ]];
 else [[ $output != *lift_audio_sw2.o* && $output != *lift_audio_core.o* && $output != *-DME1_AUDIO* ]]; fi
done
echo AUDIO_CONFIG_PASS
cc -std=gnu11 -O2 -Wall -Wextra -Werror -pthread -DLIFT_AUDIO_TEST -I"$root/tests/e2_audio/include" -I"$root/runtime/switch/source" "$root/tests/e2_audio/test_worker.c" "$root/runtime/switch/source/lift_2c0.c" "$root/runtime/switch/source/lift_audio_sw2.c" "$root/runtime/switch/source/lift_audio_core.c" "$root/runtime/switch/source/lift_audio_diag.c" -o "$tmp/worker"
timeout 10s "$tmp/worker"
AUDIO_BURST=1 timeout 10s "$tmp/worker"
AUDIO_FAIL=1 timeout 10s "$tmp/worker"
AUDIO_STOP_BLOCKED=1 timeout 10s "$tmp/worker"
AUDIO_OPEN_RACE=1 timeout 10s "$tmp/worker"
AUDIO_OPEN_RACE=1 AUDIO_FAIL=1 timeout 10s "$tmp/worker"
