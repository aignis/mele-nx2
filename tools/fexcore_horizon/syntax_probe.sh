#!/bin/bash
# Syntax-only pass over sources.txt: lists which TUs fail and the first error of each.
. "$(dirname "${BASH_SOURCE[0]}")/common.sh"
mkdir -p "$OUT/probe"
fail=0
while read -r f; do
  case "$f" in \#*|"") continue;; esac
  log="$OUT/probe/$(echo "$f" | tr / _).log"
  if "$CLANGXX" "${CXXFLAGS_ALL[@]}" -fsyntax-only "$FEX_SRC/FEXCore/Source/$f" > "$log" 2>&1; then
    echo "OK   $f"
  else
    fail=$((fail+1))
    echo "FAIL $f :: $(grep -m1 -E 'error' "$log" | cut -c1-200)"
  fi
done < "$HZ_DIR/sources.txt"
echo "failed=$fail"
