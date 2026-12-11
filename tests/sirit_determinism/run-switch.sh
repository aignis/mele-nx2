#!/bin/bash
set -euo pipefail
root=/mnt/v/masseffect/me1-sw2/out/wt-e2-t2-scene-copy
out=/mnt/v/masseffect/me1-sw2/out/e2-t3-compare
sdk=/opt/devkitpro
export DEVKITPRO=$sdk
source "$sdk/devkita64.sh"
cxx=$sdk/devkitA64/bin/aarch64-none-elf-g++
mkdir -p /tmp/me1-e2-t3-sdmc/switch
"$cxx" -std=gnu++23 -O2 -g -ffunction-sections -mcpu=cortex-a78c+crypto -mtp=soft -fPIE -I"$sdk/libounce/include" -I"$sdk/libnx/include" -I"$root/third_party/shadps4_shader/include" -c "$root/tests/sirit_determinism/switch_probe.cpp" -o "$out/probe.o"
"$cxx" -specs="$sdk/libnx/switch.specs" -mcpu=cortex-a78c+crypto -mtp=soft -fPIE -Wl,-Map,"$out/probe.map" "$out/probe.o" /tmp/me1-e2-t3-switch/libgcn_recompiler.a -L"$sdk/portlibs/switch2/lib" -L"$sdk/libounce/lib" -L"$sdk/libnx/lib" -lkaihen -lnx -o "$out/probe.elf"
python3 "$root/scripts/patch_replay_libgcc.py" "$out/probe.elf" "$out/probe-patched.elf"
elf2nro "$out/probe-patched.elf" /tmp/me1-e2-t3-sdmc/switch/probe.nro
cp "$out/state.regs" /tmp/me1-e2-t3-sdmc/state.regs
ln -sf /mnt/v/masseffect/me1-sw2/out/jobdump/run-20261122-movie/flip_001.me1cap /tmp/me1-e2-t3-sdmc/flip_001.me1cap
HOS_LOG_LEVEL=info qemu-aarch64-static -L /usr/aarch64-linux-gnu /tmp/me1-hos-build/src/hosrun --sdmc /tmp/me1-e2-t3-sdmc /tmp/me1-e2-t3-sdmc/switch/probe.nro
for f in code gcn profile runtime user spv; do cmp "$out/arm.$f" "/tmp/me1-e2-t3-sdmc/arm.$f" || exit 4; done
sha256sum "$out/arm.spv" /tmp/me1-e2-t3-sdmc/arm.spv
