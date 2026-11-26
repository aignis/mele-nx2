#!/usr/bin/env bash
set -euo pipefail
repo="$(cd "$(dirname "$0")/../.." && pwd)"
out="${1:?new output directory}"
mkdir -p "$out"
g++ -std=c++20 -I"$repo/renderer/switch_videocore/diagnostics" "$repo/tests/t351/test_plan.cpp" -o "$out/plan"
"$out/plan"
python3 "$repo/tests/t351/test_fatal.py"
python3 "$repo/tests/t338/test_ring.py"
python3 "$repo/scripts/t32_build_library.py" --output "$out/library"
python3 - "$out/library" <<'PY'
import hashlib,json,subprocess,sys
from pathlib import Path
p=Path(sys.argv[1]);m=json.loads((p/'manifest.json').read_text());lib=p/'libshadps4_videocore_sw2.a'
assert hashlib.sha256(lib.read_bytes()).hexdigest()==m['archive_sha256']
ar='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-ar'
for name in m['changed_members']:
 assert subprocess.check_output([ar,'p',str(lib),name])==(p/name).read_bytes()
assert 'lift_session_fatal_write' in subprocess.check_output(['/opt/devkitpro/devkitA64/bin/aarch64-none-elf-nm',str(p/'src__video_core__buffer_cache__buffer.cpp.o')],text=True)
print('T351_PARTIAL_PASS',m['archive_sha256'])
PY
