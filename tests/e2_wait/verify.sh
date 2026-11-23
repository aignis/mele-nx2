#!/bin/bash
set -u
root=$(cd "$(dirname "$0")/../.." && pwd)
pkg=${1:-/mnt/v/masseffect/me1-sw2/out/combined-hle-stall-review-v1}
for c in rendezvous broken-sema broken-event; do
  bash "$root/tests/e2_wait/run.sh" "$pkg" "$c" > "$root/out/e2-wait-contract/$c/run.log" 2>&1
  rc=$?
  log="$root/out/e2-wait-contract/$c/run.log"
  echo "$c exit=$rc"
  grep -E 'WAIT_OBS|PASS wait|FAIL wait' "$log"
  case $c in
    rendezvous) test "$rc" = 0 && grep -q 'PASS wait-contract' "$log" && grep -q 'WaitSema ret=8002003c yields=64' "$log" && grep -q 'WaitEventFlag ret=8002003c yields=500' "$log" && test "$(grep -c 'ret=00000000 yields=2' "$log")" = 2 || exit 1 ;;
    broken-sema) test "$rc" = 4 && grep -q 'WaitSema ret=8002003c yields=65' "$log" && grep -q 'FAIL wait-contract' "$log" || exit 1 ;;
    broken-event) test "$rc" = 7 && grep -q 'WaitEventFlag ret=8002003c yields=501' "$log" && grep -q 'FAIL wait-contract' "$log" || exit 1 ;;
  esac
done
printf 'wait-contract suite PASS\n'
