#!/bin/bash
set -euo pipefail
r=/mnt/v/masseffect/me1-sw2/out/wt-e2-t4-ceilings
h=/mnt/v/masseffect/me1-sw2/out/wt-e1-integrated-ui-movie
p=/opt/devkitpro
cc=$p/devkitA64/bin/aarch64-none-elf-gcc
args=(-O2 -mcpu=cortex-a78c+crypto -mtp=soft -fPIE -D__SWITCH__ -DLIFT_GFX=1 -DLIFT_CEILING_SINK -DLIFT_JOB_MEMORY -DLIFT_NAME=test -DLIFT_STOP=0 -DLIFT_FAULT=0 -I"$p/libounce/include" -I"$p/libnx/include" -I"$p/portlibs/switch2/include" -I"$r/runtime/switch/source" -I"$h/out/codex-imports/final" -I"$h/out/pd3-gen" -I"$r/runtime/bare")
for x in lift_ceiling lift_job_memory runtime_lift; do "$cc" "${args[@]}" -c "$r/runtime/switch/source/$x.c" -o "/tmp/e2-t4-$x.o"; done
