#!/usr/bin/env bash
set -euo pipefail
src="$(cd "$(dirname "$0")" && pwd)"
out="${1:?new output directory required}"
mkdir "$out"
source /opt/devkitpro/devkita64.sh
id="ME1-THREADCTX-$(cat "$src/main.c" "$src/worker.S" | sha256sum | cut -c1-16)"
printf '%s\n' "$id" > "$out/build-id.txt"
flags=(-O2 -g -Wall -Wextra -Werror -march=armv8.5-a -mtp=soft -fPIE -D__SWITCH__ -D__SWITCH2__ -I/opt/devkitpro/libounce/include -I/opt/devkitpro/libnx/include)
aarch64-none-elf-gcc "${flags[@]}" "-DPROBE_ID=\"$id\"" -c "$src/main.c" -o "$out/main.o"
aarch64-none-elf-gcc "${flags[@]}" -c "$src/worker.S" -o "$out/worker.o"
aarch64-none-elf-gcc -specs=/opt/devkitpro/libnx/switch.specs -march=armv8.5-a -mtp=soft -fPIE -Wl,-Map,"$out/probe.map" "$out/main.o" "$out/worker.o" -L/opt/devkitpro/libounce/lib -L/opt/devkitpro/libnx/lib -lnx -o "$out/probe.elf"
aarch64-none-elf-nm -n "$out/probe.elf" > "$out/symbols.txt"
aarch64-none-elf-objdump -d "$out/probe.elf" > "$out/disassembly.txt"
nacptool --create "$id" me1-sw2 review "$out/probe.nacp"
elf2nro "$out/probe.elf" "$out/$id.nro" --nacp="$out/probe.nacp"
sha256sum "$src/main.c" "$src/worker.S" "$out/probe.elf" "$out/probe.map" "$out/$id.nro" > "$out/SHA256SUMS"
printf 'BUILD_PASS %s\n' "$id"
