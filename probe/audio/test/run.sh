#!/bin/bash
set -euo pipefail
root=$(cd "$(dirname "$0")/../../.." && pwd)
tmp=$(mktemp -d); trap 'rm -rf "$tmp"' EXIT
cc -std=c11 -Wall -Wextra -Werror -I"$root/probe/audio/test" "$root/probe/audio/source/main.c" "$root/probe/audio/test/mock.c" -lm -o "$tmp/probe"
mkdir -p "$tmp/sdmc:/me1"
(cd "$tmp" && ./probe)
grep -q '^AUDIO_PROBE PASS played=94$' "$tmp/sdmc:/me1/audio-probe.log"
[[ $(grep -c '^append ' "$tmp/sdmc:/me1/audio-probe.log") == 94 ]]
[[ $(grep -c '^wait ' "$tmp/sdmc:/me1/audio-probe.log") == 94 ]]
echo AUDIO_PROBE_HOST_PASS
