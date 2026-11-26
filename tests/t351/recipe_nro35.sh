#!/usr/bin/env bash
set -euo pipefail
repo="$(cd "$(dirname "$0")/../.." && pwd)"
out="${1:?new output directory}"
mkdir "$out"
inc="$repo/renderer/switch_videocore/diagnostics"
g++ -std=c++20 -I"$inc" "$repo/tests/t351/test_plan.cpp" -o "$out/plan"
"$out/plan"
g++ -std=c++20 -I"$inc" -I/home/icasula/e3-t5-f952-20261123/upstream/externals/vulkan-headers/include -I/home/icasula/e3-t5-f952-20261123/upstream/externals/vma/include "$repo/tests/t351/test_import.cpp" -ldl -pthread -o "$out/import-test"
VK_DRIVER_FILES=/usr/share/vulkan/icd.d/lvp_icd.json "$out/import-test"
python3 "$repo/scripts/t32_build_library.py" --output "$out/library"
python3 - "$out/library" <<'PY'
import hashlib,json,subprocess,sys
from pathlib import Path
p=Path(sys.argv[1]); m=json.loads((p/'manifest.json').read_text()); lib=p/'libshadps4_videocore_sw2.a'
assert hashlib.sha256(lib.read_bytes()).hexdigest()==m['archive_sha256']
for name in m['changed_members']:
 assert subprocess.check_output(['/opt/devkitpro/devkitA64/bin/aarch64-none-elf-ar','p',str(lib),name])==(p/name).read_bytes()
assert any('buffer_cache.cpp.o' in x for x in m['changed_members'])
print('T351_NRO35_PASS',m['archive_sha256'])
PY
