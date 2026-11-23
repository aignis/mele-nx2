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
30f46fb21400660dd54f8a381abe975da86bebff7f34897e7c13fbb024f4871f  $bare/guest_context.c
5f918b82b88366322130495be0a0101a3d766eeceea4eafe5651b41206baa3b2  $bare/guest_context.S
a5e4d2dec00afbd10f9ccd952f4f12a3a5497a75ec0e5d945ba824a87b53d070  $pkg/objects/sw_libm_shims.c
END
sed 's/cntpct_el0/cntvct_el0/g; s/return nro_sh_call(op, block);/return mini_sh_call(op, block);/; s/extern int64_t nro_sh_call/extern int64_t mini_sh_call/' "$pkg/objects/sw_libc_shims.c" > "$out/shims.c"
sed 's/\r$//; s/^void me1_yield(void) {$/unsigned long long e2_yields; void me1_yield(void) { e2_yields++;/' "$src/lift_threads.c" > "$out/threads.c"
test "$(grep -c 'e2_yields; void me1_yield(void)' "$out/threads.c")" = 1
! grep -q cntpct_el0 "$out/shims.c"
entry=$(sed -n 's/^MINI_ENTRY := //p' "$out/config.mk")
aarch64-linux-gnu-gcc -O2 -static -no-pie -march=armv8.5-a -ffunction-sections -fdata-sections -fshort-wchar -DMINI_SYNC -DMINI_ENTRY="$entry" -DMINI_NAME='"wait"' -I"$src" -I"$bare" "$root/tests/e2_wait/adapter.c" "$root/tests/e2_wait/support.c" "$src/lift_guest_arena.c" "$out/threads.c" "$bare/threads.S" "$bare/trampoline.S" "$bare/dispatch_guest.S" "$bare/guest_call.S" "$bare/guest_context.c" "$bare/guest_context.S" "$out/dispatch_gen.c" "$out/code_000.s" "$out/shims.c" "$pkg/objects/sw_libm_shims.c" -lm -Wl,--gc-sections -o "$out/contract"
ulimit -c 0
timeout -s KILL 15s qemu-aarch64-static "$out/contract" "$out/lift/guest_image.bin"
