#!/bin/bash
set -eu
root=$(cd "$(dirname "$0")/../.." && pwd)
pkg=${1:-/mnt/v/masseffect/me1-sw2/out/combined-hle-stall-review-v1}
out="$root/out/e2-wait-contract/${2:-rendezvous}"
src="$pkg/sources/runtime/switch/source"
bare="$pkg/sources/runtime/bare"
sha256sum -c <<END
37bc14bce9c1df7223d7482a39bcc448e0423e372d19629e061cedd5f73e545a  $src/lift_threads.c
86e934dc3b5e5d235cd2a05c458eeb82099d08dd091d8eccf6f6b99298b8889d  $pkg/objects/sw_libc_shims.c
END
sed 's/return nro_sh_call(op, block);/return mini_sh_call(op, block);/; s/extern int64_t nro_sh_call/extern int64_t mini_sh_call/' "$pkg/objects/sw_libc_shims.c" > "$out/shims.c"
entry=$(sed -n 's/^MINI_ENTRY := //p' "$out/config.mk")
aarch64-linux-gnu-gcc -O2 -static -no-pie -march=armv8.5-a -ffunction-sections -fdata-sections -fshort-wchar -DMINI_SYNC -DMINI_ENTRY="$entry" -DMINI_NAME='"wait"' -I"$src" -I"$bare" "$root/tests/e2_wait/adapter.c" "$root/tests/e2_wait/support.c" "$src/lift_guest_arena.c" "$src/lift_threads.c" "$bare/threads.S" "$bare/trampoline.S" "$bare/dispatch_guest.S" "$bare/guest_call.S" "$bare/guest_context.c" "$out/dispatch_gen.c" "$out/code_000.s" "$out/shims.c" -Wl,--gc-sections -o "$out/contract"
qemu-aarch64-static "$out/contract" "$out/lift/guest_image.bin"
