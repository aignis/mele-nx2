#!/usr/bin/env bash
set -euo pipefail
repo="$(cd "$(dirname "$0")/../.." && pwd)"
out="${1:?new output directory}"
mkdir "$out"
inc="$repo/renderer/switch_videocore/diagnostics"
vk=/home/icasula/e3-t5-f952-20261123/upstream/externals/vulkan-headers/include
vma=/home/icasula/e3-t5-f952-20261123/upstream/externals/vma/include
for test in test_plan test_batch test_import; do
 g++ -std=c++20 -I"$inc" -I"$vk" -I"$vma" "$repo/tests/t351/$test.cpp" -ldl -pthread -o "$out/$test"
 VK_DRIVER_FILES=/usr/share/vulkan/icd.d/lvp_icd.json "$out/$test"
done
python3 "$repo/tests/t351/build_pc.py" --output "$out/pc" --gc 1 --budget-mib 1
python3 "$repo/tests/t351/run_pc.py" --binary "$out/pc/replay" --output "$out/replay"
python3 "$repo/scripts/t32_build_library.py" --output "$out/library"
python3 - "$out/library" <<'PY'
import hashlib,json,subprocess,sys
from pathlib import Path
p=Path(sys.argv[1]);m=json.loads((p/'manifest.json').read_text());lib=p/'libshadps4_videocore_sw2.a'
assert hashlib.sha256(lib.read_bytes()).hexdigest()==m['archive_sha256']
for n in m['changed_members']:assert subprocess.check_output(['/opt/devkitpro/devkitA64/bin/aarch64-none-elf-ar','p',str(lib),n])==(p/n).read_bytes()
print('PASS T376',m['archive_sha256'])
PY
