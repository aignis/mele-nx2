#!/bin/bash
set -euo pipefail
root=$(cd "$(dirname "$0")/../.." && pwd);cd "$root"
export DEVKITPRO=/opt/devkitpro;source "$DEVKITPRO/devkita64.sh"
rule=$'print_link_gc:\n\t@printf "%s\\n" "$(LINK_GC_FLAG)"'
check(){ local want=$1;shift; local got;got=$(make -s -f runtime/switch/Makefile.runtime-lift "$@" --eval "$rule" print_link_gc);if [[ "$got" != "$want" ]];then echo "bad flags $*: $got" >&2;exit 1;fi; }
check '-Wl,--gc-sections' GFX=1 GFX_BACKEND=videocore CEILING_SINK=0
check '-Wl,--no-gc-sections' GFX=1 GFX_BACKEND=replay CEILING_SINK=0
check '-Wl,--no-gc-sections' GFX=1 GFX_BACKEND=replay CEILING_SINK=1
check '-Wl,--no-gc-sections' GFX=1 GFX_BACKEND=videocore CEILING_SINK=1
check '-Wl,--no-gc-sections' GFX=0 GFX_BACKEND=videocore CEILING_SINK=0
check '-Wl,--no-gc-sections' GFX=0 GFX_BACKEND=replay CEILING_SINK=0
echo VC_LINK_FLAGS_PASS
