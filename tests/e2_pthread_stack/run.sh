#!/bin/bash
set -euo pipefail
root=$(cd "$(dirname "$0")/../.." && pwd)
tmp=$(mktemp -d); trap 'rm -rf "$tmp"' EXIT
cc -std=c11 -Wall -Wextra -Werror -I"$root/tests/e2_pthread_stack/include" "$root/tests/e2_pthread_stack/test.c" "$root/runtime/switch/source/lift_vc_pthread_stack.c" -o "$tmp/test"
"$tmp/test"
export DEVKITPRO=/opt/devkitpro
mkdir -p "$tmp/build-runtime-lift" "$tmp/build-runtime-lift-gfx"
rule=$'print_stack_config:\n\t@printf "%s\\n%s\\n" "$(OFILES)" "$(LDFLAGS)"'
for spec in '1 videocore 0 yes' '1 videocore 1 no' '1 replay 0 no' '1 replay 1 no' '0 videocore 0 no' '0 replay 0 no'; do
 read -r gfx backend ceiling expected <<<"$spec"
 build=build-runtime-lift; [[ $gfx == 1 ]] && build=build-runtime-lift-gfx
 output=$(make -s -C "$tmp/$build" -f "$root/runtime/switch/Makefile.runtime-lift" GFX="$gfx" GFX_BACKEND="$backend" CEILING_SINK="$ceiling" --eval "$rule" print_stack_config)
 if [[ $expected == yes ]]; then
  [[ $output == *lift_vc_pthread_stack.o* && $output == *--wrap=pthread_create* ]] || { echo "MISSING $spec" >&2; exit 1; }
 else
  [[ $output != *lift_vc_pthread_stack.o* && $output != *--wrap=pthread_create* ]] || { echo "UNEXPECTED $spec" >&2; exit 1; }
 fi
done
echo VC_PTHREAD_LINK_FLAGS_PASS
