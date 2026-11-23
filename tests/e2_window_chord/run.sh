#!/bin/bash
set -euo pipefail
root=$(cd "$(dirname "$0")/../.." && pwd)
tmp=$(mktemp -d); trap 'rm -rf "$tmp"' EXIT
cc -std=c11 -Wall -Wextra -Werror -ffunction-sections -fdata-sections -D__SWITCH__ -I"$root/tests/e2_window_chord/include" -I"$root/runtime/switch/source" "$root/tests/e2_window_chord/test.c" "$root/runtime/switch/source/lift_videocore_bridge.c" -Wl,--gc-sections -o "$tmp/test"
"$tmp/test"
