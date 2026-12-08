#!/bin/sh
# Host gate for T4065: sema_lock ownership guard after a condvar re-lock.
# LIFT_SYNC_KERNEL_STUB links the faithful kernel model instead of libnx.
set -eu
cd "$(dirname "$0")"
OUT=${TMPDIR:-/tmp}/test_sema_wait_guard
gcc -std=gnu11 -O2 -Wall -Wextra \
    -DLIFT_MUTEX_DIAG_TEST -DLIFT_SYNC_KERNEL_STUB -DLIFT_SYNC_CHECKS \
    -I. -I../../runtime/switch/source -I../mutex_recovery \
    ../../runtime/switch/source/lift_mutex_failure.c test_sema_wait_guard.c -o "$OUT"
"$OUT"
