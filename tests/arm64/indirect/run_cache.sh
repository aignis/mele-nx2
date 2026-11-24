#!/bin/bash
set -euo pipefail
root=$(cd "$(dirname "$0")/../../.." && pwd)
tmp=$(mktemp -d); trap 'rm -rf "$tmp"' EXIT
cc=aarch64-linux-gnu-gcc
for stats in 0 1; do
 flags=(-DLIFT_INDIRECT_CACHE); [[ $stats == 1 ]] && flags+=(-DLIFT_INDIRECT_STATS)
 "$cc" -static -no-pie -O2 -pthread "${flags[@]}" -I"$root/runtime/bare" "$root/tests/arm64/indirect/cache_contract.c" "$root/tests/arm64/indirect/cache_fixture.S" "$root/runtime/bare/dispatch_guest.S" -o "$tmp/test"
 if pgrep -x qemu-aarch64-st >/dev/null; then echo QEMU_BUSY >&2; exit 2; fi
 timeout 15s qemu-aarch64-static -cpu max "$tmp/test"
done
