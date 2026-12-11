#!/bin/bash
set -euo pipefail
cd /mnt/v/masseffect/wt-e1-plan-runtime
out=/mnt/v/masseffect/me1-sw2/out/t3278
mkdir -p "$out"
for mode in legacy coherent racing nocpu; do
 flags=""; [ "$mode" = legacy ] || flags="-DPRESENTATION"; [ "$mode" != racing ] || flags="$flags -DRACING"
 [ "$mode" != nocpu ] || flags="$flags -DNO_CPU"
 aarch64-linux-gnu-gcc -static -O2 -Wall -Wextra -Werror -pthread $flags -Iruntime/switch/source -Iruntime/switch/profiler scripts/t3278/bank.c runtime/switch/source/lift_profile_integration.c runtime/switch/source/lift_session.c scripts/t3278/stubs.c -o "$out/$mode"
 qemu-aarch64-static "$out/$mode"
done
aarch64-linux-gnu-gcc -static -O2 -Wall -Wextra -Werror -pthread -Iruntime/switch/source -Iruntime/switch/profiler scripts/t3278/session.c runtime/switch/source/lift_session.c scripts/t3278/stubs.c -o "$out/session"
for mode in normal no-attach attach-failure; do qemu-aarch64-static "$out/session" "$mode"; done
