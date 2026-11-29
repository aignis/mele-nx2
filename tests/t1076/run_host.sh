#!/bin/sh
# T1076 host regressions: ring logic (sanitizers) + Vulkan glue on lavapipe (armed and disarmed).
set -eu
R=$(cd "$(dirname "$0")/../.." && pwd)
D=$R/renderer/switch_videocore/diagnostics
O=${T1076_OUT:-/tmp/t1076-host}
mkdir -p "$O"
g++ -std=c++17 -O1 -Wall -Wextra -I"$D" "$R/tests/t1076/ring_test.cpp" -o "$O/ring_test"
"$O/ring_test"
g++ -std=c++17 -O1 -fsanitize=address,undefined -I"$D" "$R/tests/t1076/ring_test.cpp" -o "$O/ring_test_asan"
"$O/ring_test_asan"
FLAG="$O/enable.flag"
rm -f "$FLAG"; : > "$FLAG"
g++ -std=c++17 -O1 -Wall -I"$D" "-DT1076_ENABLE_PATH=\"$FLAG\"" "$R/tests/t1076/vk_lavapipe_test.cpp" -o "$O/vk_on" -ldl
g++ -std=c++17 -O1 -Wall -I"$D" "-DT1076_ENABLE_PATH=\"$O/absent.flag\"" "$R/tests/t1076/vk_lavapipe_test.cpp" -o "$O/vk_off" -ldl
export VK_ICD_FILENAMES=/usr/share/vulkan/icd.d/lvp_icd.json
"$O/vk_on" on
"$O/vk_off" off
