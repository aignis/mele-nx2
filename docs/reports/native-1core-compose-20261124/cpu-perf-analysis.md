# CPU performance analysis: native 1-core vs cooperative (offline, 2026-11-24)

Offline only: existing logs and ELFs, no new runs. Host PCs from the 1 Hz `HOST_SAMPLE` lines are
symbolized with each run's own `lift-host` (`nm`), script `scripts/e1_perf_profile.py`.

Runs:
- COOP: cooperative formal gate `e2-indirect-formal-7caaa2fe` (integration 05 base, indirect cache),
  log SHA b68d1d4f.
- N532: native paced, 5481c03d, #532, log 410e09f6.
- NC78: native paced 1 core, composition 591a7b98 + bench input (c78e023a gate2), log 409981ba.

## 1. Same work, slower execution

| Metric | COOP | N532 | NC78 |
|---|---|---|---|
| IME opened (s) | 598.3 | 1065.0 | 1183.6 |
| Flips at IME | 3221 | 5362 | 5653 |
| Fast HLE calls at IME | 59.89 M | 60.16 M | n/a (counter not in build) |
| Fast HLE calls/s to IME | 100.1 k | 56.5 k | n/a |
| First pad read (s) | n/a | 778.2 | 887.0 |
| IME − first pad (s) | — | 286.8 | 296.6 |
| WG HLE calls at first pad / at IME | n/a | 27.61 M / 43.72 M | 28.98 M / 45.07 M |
| WG HLE calls/s to first pad | n/a | 35.5 k | 32.7 k |
| First completed flip (s) | — | 13.0 | 19.7 |

- The fast-HLE counter shows COOP and N532 doing the same guest work before IME (59.9 M vs 60.2 M
  calls, 0.4% apart). Native needs 1.78x the wall time for it: lower throughput, not a different path.
  The flip rate is similar (about 5/s), so native presents about 1.7x more frames before IME. The
  render loop is not what limits progress; guest work per second is.
- Host-sample profile (share of samples):

| Category | COOP | N532 | NC78 |
|---|---|---|---|
| guest code + guest context getter (`_recomp_guest_context_v2`, lifted `L_fn_*`) | ~87% | ~37% | ~40% |
| sync: `__lll_lock_wake`, `pthread_cond_broadcast`, futex/lock waits | 0.2% | 23.3% | 20.5% |
| yield/sleep: `clock_nanosleep`, `sched_yield` | 0.2% | 14.8% | 13.3% |
| dispatch/lookup: `recomp_lookup_guest`, `_recomp_indirect_call/jump`, `me1_diag_block` | 1.0% | 13.4% | 15.2% |
| HLE/shims | 6.0% | 6.4% | 6.0% |

  Top native symbols (NC78): `__lll_lock_wake` 121, `_recomp_guest_context_v2` 116,
  `clock_nanosleep` 93, `recomp_lookup_guest` 88, `sched_yield` 67, `pthread_cond_broadcast` 50,
  `_recomp_indirect_call` 49. In COOP, `_recomp_guest_context_v2` alone is 206/598.
  About 45-50% of native host samples go to sync + yield/sleep + lookup, against about 2% in COOP.
  1/(1−0.45) ≈ 1.8, consistent with the measured 1.78x.
- Caveat: qemu-user delivers signals at translation-block boundaries, so function entries are
  overrepresented (105/116 `_recomp_guest_context_v2` samples sit exactly at its entry). The shares
  are a QEMU profile, not a Switch 2 profile.

### The extra ~119 s of NC78 over N532

- About 109 s of the 119 s accumulate before the first pad read (887.0 vs 778.2 s); IME − pad is
  similar (296.6 vs 286.8 s). Startup is already 6.7 s later (first flip 19.7 vs 13.0 s).
- NC78 issues 5.0% more WG HLE calls up to the pad (28.98 M vs 27.61 M) at an 8% lower rate
  (32.7 k/s vs 35.5 k/s). Together that is about +13%, which matches 887/778 = 1.14. Part of the
  "extra work" is a consequence of being slower: polling and timed waits run more often per unit of
  progress.
- The profiles are statistically indistinguishable: lookup 15.2% vs 13.4%, sync 20.5% vs 23.3%,
  sleep 13.3% vs 14.8%. No single composition change shows up. The candidates (indirect cache path
  under native threads, audio actions outside io_lock, double-join reservation) touch code that does
  not appear in the top samples. With one run per side, run-to-run variance of native scheduling is
  not excluded.
- Objective test: an A/A pair of NC78 (same ELF twice) plus one N532 rebuild without owner probe.
  If the A/A spread is ≥ about 100 s, the difference is noise.

## 2. Main CPU bottlenecks for Switch 2 and how to validate them

1. Native mode: wake/sleep storms in the scheduler (about 35% of native samples).
   `lift_threads.c` broadcasts `thread_changed` on every state change (create/complete/join/launch),
   which wakes every waiter (thundering herd on one core), and native backoff ends in
   `clock_nanosleep` / `sched_yield` (`lift_spin_yield`, `native_backoff_rounds`). With all guest
   threads on one core, each spurious wake costs a full context switch.
   Fix: targeted wakeups (per-slot cond or `signal` to the right waiter; semaphores already have
   ordered grant); on one core, yield straight to a runnable thread instead of timed sleeps; shorten
   hold times of `thread_lock`/`sema_lock` around broadcasts.
   Metric: counters for cond broadcasts, futex wakes and nanosleeps per second (new
   `LIFT_NATIVE_STATS`), share of sync+sleep samples, IME time. Expected: most of the 1.78x gap
   (target IME within about 1.2x of COOP).
2. Native mode: indirect dispatch falls back to `recomp_lookup_guest` (13-15% vs 1% in COOP). Even
   with the cache (NC78), lookup samples are not lower than without it (N532). Either the fast path
   misses more under native threads (shared 4096-entry table thrashed by about 30 threads, quota
   check on the native main thread) or the lookups come from paths that never use the cache
   (thread entry, guest callbacks).
   Validation: build with `LIFT_INDIRECT_STATS` and count hits/misses per thread and per call site.
   Fix depends on the result: a larger or per-thread table, or caching the callback/entry paths.
   Expected: up to about 10% of native time.
3. Both modes, and the only one that matters for the current 06 NRO: the per-dispatch guest context
   getter. `_recomp_guest_context_v2` is called on every indirect dispatch and guest callback
   (`dispatch_guest.S:138`, `guest_call.S:39/47`). It is a TLS read, load and branch (on Switch,
   `tpidrro_el0` → [x+0x1f8]) and is the hottest symbol in COOP (34% of samples, inflated by QEMU
   entry bias).
   Fix: keep the context pointer in a reserved callee-saved register inside lifted code and the
   dispatcher, or inline the TLS load at call sites and skip the null fallback for bound threads.
   Validation: on Switch 2 hardware, the NRO sampler (lift_nro_io/lift_perf) PC histogram and a call
   counter; in QEMU, an A/B of COOP IME time with only this change. Expected: a few percent to 10% of
   guest CPU, to be confirmed on hardware because of the QEMU bias.

Priority: (1) for native viability, (2) cheap to measure first, (3) for the 06 line on hardware. For
06 (cooperative), sync, sleep and lookup are only about 2% of samples, so its CPU cost is guest code
and the per-dispatch context path. The decisive measurement is a hardware PC profile, since the
QEMU profile is biased.
