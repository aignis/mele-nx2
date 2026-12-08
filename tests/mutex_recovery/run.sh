#!/bin/sh
# Host gate for T4051: build the observer against switch_stub.h and run it.
set -eu
cd "$(dirname "$0")"
OUT=${TMPDIR:-/tmp}/test_mutex_recovery
gcc -std=gnu11 -O2 -Wall -Wextra -DLIFT_MUTEX_DIAG_TEST -I. \
    ../../runtime/switch/source/lift_mutex_failure.c test_mutex_recovery.c -o "$OUT"
"$OUT"
