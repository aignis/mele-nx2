#!/bin/bash
set -euo pipefail
root=$(cd "$(dirname "$0")/.." && pwd)
out=$(realpath -m "$1")
source_dir=$(realpath "$2")
domain=$(realpath "$3")
pc_build=$(realpath "$4")
main_source=$(realpath "${5:-$root/renderer/offscreen/nonsparse_bda_probe.cpp}")
artifact=${6:-ME1-BDA-F952}
case "$artifact" in *[!A-Z0-9-]*|"") echo "invalid artifact name";exit 2;;esac
case "$main_source" in "$root"/renderer/offscreen/*) ;; *) echo "source outside renderer experiment";exit 2;;esac
case "$out" in "$root"/out/*) ;; *) echo "output outside experimental root";exit 2;;esac
case "$source_dir" in "$root"/out/*) ;; *) echo "source outside experimental root";exit 2;;esac
mkdir -p "$out"
source /opt/devkitpro/devkita64.sh
export DEVKITPRO=/opt/devkitpro
cxx=$DEVKITPRO/devkitA64/bin/aarch64-none-elf-g++
flags=(-std=gnu++23 -O2 -g -D__SWITCH__ -DVULKAN_HPP_ENABLE_DYNAMIC_LOADER_TOOL=0 -ffunction-sections -fdata-sections -mcpu=cortex-a78c+crypto -mtp=soft -fPIE
 -I"$domain/include" -I"$pc_build" -I"$source_dir/src" -I"$root/renderer/offscreen"
 -I/mnt/c/src/shadPS4/externals/ext-boost -I/mnt/c/src/shadPS4/build/_deps/fmt-src/include -I/mnt/c/src/shadPS4/externals/spdlog/include
 -I/mnt/c/src/shadPS4/externals/tracy/public -I/mnt/c/src/shadPS4/externals/magic_enum/include
 -I/mnt/c/src/shadPS4/externals/vma/include -I/mnt/c/src/shadPS4/externals/vulkan-headers/include
 -I$DEVKITPRO/portlibs/switch2/include -I$DEVKITPRO/libounce/include -I$DEVKITPRO/libnx/include -Wno-attributes)
cd "$out"
printf '%q ' "$cxx" "${flags[@]}" > compile-flags.txt
"$cxx" "${flags[@]}" -c "$pc_build/normal_allocator.cpp" -o allocator.o > allocator-build.txt 2>&1
"$cxx" "${flags[@]}" -c "$source_dir/src/video_core/renderer_vulkan/vk_common.cpp" -o vk_common.o > vk-common-build.txt 2>&1
"$cxx" "${flags[@]}" -c "$main_source" -o probe.o > probe-build.txt 2>&1
"$cxx" -specs=$DEVKITPRO/libnx/switch.specs -mcpu=cortex-a78c+crypto -mtp=soft -fPIE -Wl,-Map,"$artifact.map" allocator.o vk_common.o probe.o -L$DEVKITPRO/portlibs/switch2/lib -L$DEVKITPRO/libounce/lib -L$DEVKITPRO/libnx/lib -lvulkan -lkaihen -lnx -o "$artifact.elf" > link.txt 2>&1
python3 "$root/scripts/patch_replay_libgcc.py" "$artifact.elf" "$artifact-patched.elf"
nacptool --create "$artifact" me1-sw2 0.1 "$artifact.nacp"
elf2nro "$artifact-patched.elf" "$artifact.nro" --nacp="$artifact.nacp"
python3 "$root/scripts/check_nro.py" "$artifact.nro" "$artifact-patched.elf" > static.txt
sha256sum "$artifact.nro" "$artifact-patched.elf" /opt/devkitpro/portlibs/switch2/lib/libouncevk.a > hashes.txt
