#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/../.."
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
c++ -std=c++23 -O2 -Wall -Wextra -Werror -pthread -Irenderer/switch_videocore/include ${XXHASH_INCLUDE:+-I"$XXHASH_INCLUDE"} tests/t521/cache_save.cpp -o "$tmp/cache-save"
"$tmp/cache-save" "$tmp/data"

cat > "$tmp/identity.cpp" <<'CPP'
extern "C" const char* lift_session_build(){return "t521-build-A";}
CPP
c++ -std=c++23 -O2 -Wall -Wextra -Werror -pthread -Irenderer/switch_videocore/include ${XXHASH_INCLUDE:+-I"$XXHASH_INCLUDE"} renderer/switch_videocore/tests/cache_io_negative.cpp "$tmp/identity.cpp" -o "$tmp/cache-negative"
"$tmp/cache-negative" "$tmp/negative"
