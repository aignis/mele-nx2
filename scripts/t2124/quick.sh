#!/bin/sh
set -eu
root=$(CDPATH= cd -- "$(dirname -- "$0")/../.." && pwd)
build=/tmp/me1-build/t2124
mkdir -p "$build"
gcc -std=c11 -D_POSIX_C_SOURCE=200809L -O2 -Wall -Wextra -Werror -ffunction-sections -fdata-sections "$root/renderer/probe/test_sparse.c" -Wl,--gc-sections -lvulkan -o "$build/test"
"$build/test"
/opt/devkitpro/devkitA64/bin/aarch64-none-elf-gcc -std=gnu11 -O2 -Wall -Wextra -Werror -D__SWITCH__ -I/opt/devkitpro/libounce/include -I/opt/devkitpro/portlibs/switch2/include -fsyntax-only "$root/probe/sparse/source/main.c"
echo 'PASS Switch syntax; no NRO generated'
