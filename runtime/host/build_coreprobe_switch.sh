set -eu
cd /mnt/v/masseffect/me1-sw2
export DEVKITPRO=/opt/devkitpro
. /opt/devkitpro/devkita64.sh
D=runtime/switch/build-coreprobe-e1
mkdir -p "$D"
for n in 146 366; do
 python3 tools/instrument_core_probe_switch.py out/lift-elf-noflagm2/code_$n.s "$D/code_$n.s"
 aarch64-none-elf-gcc -mcpu=cortex-a78c+crypto -mtp=soft -fPIE -c "$D/code_$n.s" -o "$D/code_$n.o"
done
sed '/^PROBE core_probe_iter_asm/,$d' runtime/host/core_probe.S > "$D/probe.S"
aarch64-none-elf-gcc -mcpu=cortex-a78c+crypto -mtp=soft -fPIE -c "$D/probe.S" -o "$D/probe.o"
aarch64-none-elf-gcc -mcpu=cortex-a78c+crypto -mtp=soft -fPIE -O2 -I/opt/devkitpro/libnx/include -I/opt/devkitpro/libounce/include -c runtime/host/core_probe_switch.c -o "$D/probe_c.o"
python3 - "$PWD" <<'PY'
import sys
from pathlib import Path
root=Path(sys.argv[1]); src=root/'out/runtime-lift-c42-noflagm2-objects-lift-elf-noflagm2.rsp'; s=src.read_text()
for n in (146,366): s=s.replace(str(root/f'out/lift-elf-noflagm2/code_{n}.o'),str(root/f'runtime/switch/build-coreprobe-e1/code_{n}.o'))
(root/'runtime/switch/build-coreprobe-e1/corpus.rsp').write_text(s)
PY
cd runtime/switch/build-runtime-lift-c42-noflagm2
O=/mnt/v/masseffect/me1-sw2/runtime/switch/build-coreprobe-e1
/opt/devkitpro/devkitA64/bin/aarch64-none-elf-gcc -specs=/opt/devkitpro/libnx/switch.specs -Wl,--no-gc-sections -g -mcpu=cortex-a78c+crypto -mtp=soft -fPIE @"$O/corpus.rsp" *.o "$O/probe.o" "$O/probe_c.o" -L/opt/devkitpro/portlibs/switch2/lib -L/opt/devkitpro/libounce/lib -L/opt/devkitpro/libnx/lib -L/opt/devkitpro/portlibs/switch/lib -lkaihen -lvulkan -lnx -o "$O/coreprobe.elf"
elf2nro "$O/coreprobe.elf" /mnt/v/masseffect/me1-sw2/dist/runtime-lift-c42-coreprobe.nro --nacp=/mnt/v/masseffect/me1-sw2/runtime/switch/runtime-lift-c42-noflagm2.nacp
