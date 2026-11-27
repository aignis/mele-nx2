#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/../.."
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
cc -std=gnu11 -Wall -Wextra -Werror -Iruntime/switch/source tests/t540/input_capture.c runtime/switch/source/lift_overlay.c -o "$tmp/input-capture"
"$tmp/input-capture"
cc -std=gnu11 -Wall -Wextra -Werror tests/t470_overlay_core_test.c runtime/switch/source/lift_overlay.c -o "$tmp/overlay-core"
"$tmp/overlay-core"
