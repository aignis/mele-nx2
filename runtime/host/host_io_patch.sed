/^static LiftMutex \*service_lock/i\#define ME1_IO_HLE_ROUTED 1
# Opt-in (make IO_HLE=1): route scePad*/sceAudioOut*/sceUserService* to runtime/switch/source/lift_hle_io.c
# (silent state machines with shadPS4 semantics) instead of the inline stubs of runtime/bare/libc_shims.c.
# runtime/bare is not edited; this only patches the generated bench copy of the shim.
/^    if (str_pref(name, "sceUserService")) {/i\    { extern int me1_io_hle(const char *, const uint64_t *, uint8_t *, uint64_t, uint64_t *); uint64_t _me1_io; if (me1_io_hle(name, a, guest, GUEST_SIZE, \&_me1_io)) return _me1_io; }
