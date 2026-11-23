# Heap invalidation integration

The common helpers in `lift_heap.c` cover both the ordinary HLE and Tier 2
paths. When integrating bridge 70ce88ae, resolve its `realloc` conflict by
retaining the common helper call and removing the bridge's former inline
`realloc` invalidations. Keeping both would notify the backend twice. Preserve
the bridge's unrelated `free` and `Reallocalign` invalidations.

Run `bash tests/e2_t7d/run_vc_bridge.sh /mnt/v/masseffect/me1-sw2/.git
/home/icasula/e2-t7d/vc-real-70ce88ae` on the existing WSL setup. The harness
selects the HLE or Tier 2 entry point according to `ME1_FAST_TIER2`; it checks
each trace against expected ranges and compares the traces byte for byte.
