#!/bin/bash
# Makefile config contract: ME1_NATIVE_1CORE default 0 (cooperative), 1 adds -DLIFT_NATIVE_1CORE.
set -euo pipefail
root=$1; export DEVKITPRO=/opt/devkitpro
tmp=$(mktemp -d)/build-runtime-lift-gfx; mkdir -p "$tmp"
rule=$'print_cfg:\n\t@printf "%s\\n" "$(CFLAGS)"'
for v in default 0 1; do
  if [[ $v == default ]]; then args=(); else args=(ME1_NATIVE_1CORE=$v); fi
  out=$(make -s -C "$tmp" -f "$root/runtime/switch/Makefile.runtime-lift" GFX=1 GFX_BACKEND=videocore ME1_AUDIO=1 "${args[@]}" --eval "$rule" print_cfg)
  n=$(grep -o -- '-DLIFT_NATIVE_1CORE' <<<"$out" | wc -l || true); a=$(grep -o -- '-DME1_AUDIO' <<<"$out" | wc -l || true)
  echo "ME1_NATIVE_1CORE=$v native_flag=$n audio_flag=$a"
  if [[ $v == 1 ]]; then [[ $n -ge 1 ]]; else [[ $n == 0 ]]; fi
  [[ $a -ge 1 ]]
done
echo NATIVE_1CORE_CONFIG_PASS
