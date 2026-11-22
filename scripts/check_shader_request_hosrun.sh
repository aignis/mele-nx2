#!/bin/bash
# Native Switch ABI: record a normal-mode miss, replay it and feed the same file
# to the real package producer. All outputs are local hosrun SD fixtures.
set -euo pipefail
root=$(cd "$(dirname "$0")/.." && pwd)
input=$(realpath "$1")
hosrun=$(realpath "$2")
build=$(realpath -m "$3")
source /opt/devkitpro/devkita64.sh
export DEVKITPRO=/opt/devkitpro
make -C "$root/runtime/switch" -f Makefile.gcnlib -j8
mkdir -p "$build/sdmc/switch" "$build/sdmc/requests"
cd "$build"
cxx=$DEVKITPRO/devkitA64/bin/aarch64-none-elf-g++
flags=(-std=gnu++23 -O2 -g -D__SWITCH__ -DLIFT_NOLOG -ffunction-sections -mcpu=cortex-a78c+crypto -mtp=soft -fPIE -I"$DEVKITPRO/libounce/include" -I"$DEVKITPRO/libnx/include" -I"$root/third_party/shadps4_shader/include")
build_probe() {
    "$cxx" "${flags[@]}" -c "$1" -o probe.o
    "$cxx" -specs="$DEVKITPRO/libnx/switch.specs" -mcpu=cortex-a78c+crypto -mtp=soft -fPIE probe.o "$root/runtime/switch/build-gcnlib/libgcn_recompiler.a" -L"$DEVKITPRO/portlibs/switch2/lib" -L"$DEVKITPRO/libounce/lib" -L"$DEVKITPRO/libnx/lib" -lkaihen -lnx -o probe.elf
    python3 "$root/scripts/patch_replay_libgcc.py" probe.elf probe-patched.elf
    nacptool --create ME1-SHADER-REQUEST me1-sw2 1.0 probe.nacp
    elf2nro probe-patched.elf sdmc/switch/probe.nro --nacp=probe.nacp
    python3 "$root/scripts/check_nro.py" sdmc/switch/probe.nro probe-patched.elf > static.txt
}
build_probe "$root/runtime/switch/test/test_shader_request_capture.cpp"
cp sdmc/switch/probe.nro request-probe.nro
cp "$input" sdmc/request.me1req
HOS_LOG_LEVEL=info qemu-aarch64-static -L /usr/aarch64-linux-gnu "$hosrun" --sdmc "$build/sdmc" "$build/sdmc/switch/probe.nro"
cat sdmc/request-result.txt
grep -q '^SHADER_REQUEST_CAPTURE_PASS ' sdmc/request-result.txt
cp sdmc/miss-code.me1req sdmc/requests/
cp sdmc/miss-variant.me1req sdmc/requests/
printf '%s\n' miss-code.me1req miss-variant.me1req > sdmc/requests.txt
build_probe "$root/runtime/switch/test/produce_shader_package.cpp"
cp sdmc/switch/probe.nro producer-probe.nro
HOS_LOG_LEVEL=info qemu-aarch64-static -L /usr/aarch64-linux-gnu "$hosrun" --sdmc "$build/sdmc" "$build/sdmc/switch/probe.nro"
cat sdmc/producer.txt
grep -q '^NATIVE_PACKAGE_PASS .*generation_compiles=2 verification_compiles=0 requests=2' sdmc/producer.txt
python3 "$root/scripts/test_shader_request_faults.py" "$build" "$hosrun"
# The two real VS requests retain their independent functional references.
if [[ $# -eq 5 ]]; then
    cp "$4" sdmc/requests/vs-0005.me1req
    cp "$5" sdmc/requests/vs-0688.me1req
    printf '%s\n' miss-code.me1req miss-variant.me1req vs-0005.me1req vs-0688.me1req > sdmc/pairs.txt
    build_probe "$root/runtime/switch/test/test_shader_exact.cpp"
    cp sdmc/switch/probe.nro exact-probe.nro
    HOS_LOG_LEVEL=info qemu-aarch64-static -L /usr/aarch64-linux-gnu "$hosrun" --sdmc "$build/sdmc" "$build/sdmc/switch/probe.nro"
    cat sdmc/exact.txt
    grep -q '^EXACT_SELECTION_PASS pairs=2 selections=8 ' sdmc/exact.txt
fi
echo 'SHADER_REQUEST_HOSRUN_PASS first_misses=2 native_producer=1 strict_verifier_translations=0'
