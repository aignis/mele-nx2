# Fast libc contract

Optional `ME1_FAST_HLE=1` enables six direct PLT entries after the initial 48 HLE trace records. The generated trampoline bypasses them if the HLE limit, diagnostics, heap statistics or compiled HLE history are active. Switch builds with an HLE trace ring or full logging keep the fast path disabled, even when the diagnostic UI is off. It maps names through the generated import map, checks alignment and range, saves guest x8-x15 and frame/link registers, and consumes one guest return address. Heap operations return to the original dispatcher if uninitialized, disabled, traced, configured with `ME1_HEAP_ZERO`, or if a free is invalid. A failed free is not attempted before the fallback. `lift_fast_hle_calls` counts successful direct returns.

The memcpy fast path deliberately uses memmove: overlapping destination above source differs from bare `hle_dispatch`'s forward copy. The existing outer `host_shim_hit` memory path already uses memmove. Invalid UTF-16 pointers are checked only against the fast implementation; bare wcscmp has no bounds check. Counters increment on invalid fast memory ranges. No performance or game-correctness claim follows from the small tests.

From WSL, the exact local clean host build used for this checkout (the build directory must be absent or empty; the named directory is scratch and does not modify the shared historical objects):

```sh
mkdir -p /tmp/e2-t7-host-build
python3 /mnt/v/masseffect/me1-sw2/out/wt-e2-t7-fast-libc/tests/e2_fast_libc/build_host.py
bash /mnt/v/masseffect/me1-sw2/out/wt-e2-t7-fast-libc/tests/e2_fast_libc/run.sh /tmp/e2-t7-host-build /mnt/v/masseffect/me1-sw2/out/wt-e1-integrated-ui-movie/out/codex-imports/final /tmp/e2-t7-final-tests
```

`build_host.py` selects 466 previously produced corpus objects from the historical link map and compiles all host support anew; these external game-derived artifacts are not in Git. The short QEMU tests exercise real HLE memory dispatch and heap dispatch, bounds, UTF-16 comparisons, overlap in both directions, invalid frees, the generated trampoline including preserved registers and fallback gates, and a synthetic import map with shared shim identities. No long QEMU run or console execution was performed.
