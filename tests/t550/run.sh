#!/bin/bash
set -euo pipefail
root=$(cd "$(dirname "$0")/../.." && pwd)
tmp=$(mktemp -d); trap 'rm -rf "$tmp"' EXIT
cc -std=gnu11 -O2 -Wall -Wextra -Werror -DME1_AUDIO -DME1_IO_NO_MAILBOX -ffunction-sections -fdata-sections -I"$root/runtime/switch/source" "$root/tests/t550/lifecycle.c" "$root/runtime/switch/source/lift_hle_io.c" "$root/runtime/switch/source/lift_rumble.c" "$root/runtime/switch/source/lift_audio_core.c" "$root/runtime/switch/source/lift_audio_diag.c" -Wl,--gc-sections -o "$tmp/test"
"$tmp/test"
