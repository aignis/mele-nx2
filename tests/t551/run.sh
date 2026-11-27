#!/bin/bash
set -euo pipefail
root=$(cd "$(dirname "$0")/../.." && pwd)
tmp=$(mktemp -d); trap 'rm -rf "$tmp"' EXIT
cc -std=gnu11 -O2 -Wall -Wextra -Werror -fsanitize=undefined -DME1_IO_NO_MAILBOX -I"$root/tests/t549" -I"$root/runtime/switch/source" "$root/tests/t551/test_hle_rumble.c" "$root/runtime/switch/source/lift_rumble.c" "$root/runtime/switch/source/lift_rumble_hid.c" "$root/runtime/switch/source/lift_hle_io.c" "$root/runtime/switch/source/overlay.c" -pthread -lm -Wl,--wrap=pthread_mutex_lock -Wl,--wrap=pthread_mutex_unlock -o "$tmp/test"
"$tmp/test"
