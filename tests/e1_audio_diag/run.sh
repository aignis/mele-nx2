#!/bin/bash
set -euo pipefail
root=$(cd "$(dirname "$0")/../.." && pwd)
tmp=$(mktemp -d); trap 'rm -rf "$tmp"' EXIT
c++ -std=c++20 -O2 -fno-exceptions -I"$root/runtime/switch/source" -c "$root/runtime/switch/source/lift_audio3d.cpp" -o "$tmp/audio3d.o"
cc -std=gnu11 -O2 -I"$root/runtime/switch/source" -c "$root/runtime/switch/source/lift_rumble.c" -o "$tmp/rumble.o"
cc -std=gnu11 -O2 -Wall -Wextra -Werror -DME1_AUDIO -DME1_IO_NO_MAILBOX -ffunction-sections -fdata-sections -I"$root/runtime/switch/source" "$root/tests/e2_audio/test_hle.c" "$root/runtime/switch/source/lift_hle_io.c" "$root/runtime/switch/source/lift_audio_core.c" "$root/runtime/switch/source/lift_audio_diag.c" -Wl,--gc-sections "$tmp/audio3d.o" "$tmp/rumble.o" -lstdc++ -pthread -o "$tmp/hle"
"$tmp/hle"
cc -std=gnu11 -O2 -Wall -Wextra -Werror -pthread -DLIFT_AUDIO_TEST -I"$root/tests/e2_audio/include" -I"$root/runtime/switch/source" "$root/tests/e2_audio/test_worker.c" "$root/runtime/switch/source/lift_audio_sw2.c" "$root/runtime/switch/source/lift_audio_core.c" "$root/runtime/switch/source/lift_audio_diag.c" -o "$tmp/worker"
timeout 10s "$tmp/worker"
AUDIO_BURST=1 timeout 10s "$tmp/worker"
AUDIO_FAIL=1 timeout 10s "$tmp/worker"
AUDIO_APPEND_FAIL=1 timeout 10s "$tmp/worker"
AUDIO_STOP_BLOCKED=1 timeout 10s "$tmp/worker"
cc -std=gnu11 -O2 -Wall -Wextra -Werror -pthread -DLIFT_AUDIO_TEST -DAUDIO_DIAG_HLE_TEST -DME1_AUDIO -DME1_IO_NO_MAILBOX -ffunction-sections -fdata-sections -I"$root/tests/e2_audio/include" -I"$root/runtime/switch/source" "$root/tests/e2_audio/test_worker.c" "$root/runtime/switch/source/lift_audio_sw2.c" "$root/runtime/switch/source/lift_audio_core.c" "$root/runtime/switch/source/lift_audio_diag.c" "$root/runtime/switch/source/lift_hle_io.c" -Wl,--gc-sections "$tmp/audio3d.o" "$tmp/rumble.o" -lstdc++ -pthread -o "$tmp/hle-real"
timeout 10s "$tmp/hle-real"
AUDIO_FAIL=1 timeout 10s "$tmp/hle-real"
cc -std=c11 -O2 -Wall -Wextra -Werror -pthread -I"$root/runtime/switch/source" "$root/tests/e1_audio_diag/snapshot.c" "$root/runtime/switch/source/lift_audio_diag.c" "$root/runtime/switch/source/lift_audio_core.c" -o "$tmp/snapshot"
cc -std=c11 -O2 -Wall -Wextra -Werror -pthread -I"$root/runtime/switch/source" "$root/tests/e1_audio_diag/reader.c" "$root/runtime/switch/source/lift_audio_diag.c" "$root/runtime/switch/source/lift_audio_core.c" -o "$tmp/reader"
"$tmp/reader"
cc -std=c11 -O2 -Wall -Wextra -Werror -I"$root/runtime/switch/source" -c "$root/runtime/switch/source/lift_audio_diag.c" -o "$tmp/diag.o"
cc -std=c11 -O2 -Wall -Wextra -Werror -I"$root/runtime/switch/source" -c "$root/runtime/switch/source/lift_audio_core.c" -o "$tmp/core.o"
c++ -std=c++17 -O2 -Wall -Wextra -Werror -I"$root/runtime/switch/source" "$root/tests/e1_audio_diag/api_cpp.cpp" "$tmp/diag.o" "$tmp/core.o" -o "$tmp/cpp-reader"
"$tmp/cpp-reader"
"$tmp/snapshot"
cc -std=gnu11 -O2 -DME1_IO_NO_MAILBOX -I"$root/runtime/switch/source" "$root/runtime/host/test_io_hle.c" "$root/runtime/switch/source/lift_hle_io.c" "$root/runtime/switch/source/overlay.c" "$tmp/rumble.o" -o "$tmp/off"
"$tmp/off"
# OFF has no diagnostic or backend linkage; no audio implementation objects used above.
if nm -u "$tmp/off" | grep -E 'lift_audio'; then exit 1; fi
echo AUDIO_OFF_NO_DIAGNOSTIC_LINK_PASS
bash "$root/tests/e2_audio/audit_switch.sh"

cc -std=c11 -O2 -Wall -Wextra -Werror -pthread -I"$root/runtime/switch/source" "$root/tests/e1_audio_diag/imports.c" "$root/runtime/switch/source/lift_audio_diag.c" "$root/runtime/switch/source/lift_audio_core.c" -o "$tmp/imports"
"$tmp/imports"

python3 - "$root" <<'PY'
from pathlib import Path
import re,sys
p=Path(sys.argv[1])
known=set(re.findall(r'\bsce(?:Ajm|Ngs2|Audio3d)\w*',(p/'data/aerolib.csv').read_text()))
covered=set(re.findall(r'"(sce\w+)"',(p/'runtime/switch/source/lift_audio_imports.inc').read_text()))
assert known==covered
assert sum(len(n)+44 for n in known)+200<24576
print('AUDIO_IMPORT_CATALOGUE_146_AND_MAX_LINE_PASS')
PY
