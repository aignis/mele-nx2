# The host bench must not spend minutes scanning the whole 3.5 GiB guest arena if
# a malformed wide format string is not NUL-terminated.  Real UE formats here are
# short; preserve the normal loop while bounding this diagnostic platform path.
s/for (uint64_t i = 0; gok(fmt + i \* (uint64_t)isz, (uint64_t)isz); i++) {/for (uint64_t i = 0; i < 0x10000u \&\& gok(fmt + i * (uint64_t)isz, (uint64_t)isz); i++) {/
/if (out && gok(out, 8)) \*\(uint64_t \*\)\(void \*\)\(guest + out\) = \(uint64_t\)\(idx + 1\);/a\        me1_switch_to(idx);/
# Host-only cooperative equivalent of bare timer preemption for a zero-duration sleep.
s/me1_sleep_ns(rdi \* 1000u);/if (!rdi) me1_yield(); else me1_sleep_ns(rdi * 1000u);/
