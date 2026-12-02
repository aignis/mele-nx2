#include <inttypes.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "lift_guest_arena.h"

extern int me1_current_slot(void);

void me1_host_sync_flag_probe(const uint8_t *base, uint64_t guest_sp, uint64_t fn) {
    static int enabled = -1;
    static unsigned count_25570;
    static unsigned count_25630;
    if (enabled < 0) {
        const char *e = getenv("ME1_SYNC_FLAG_PROBE");
        enabled = e && *e && strcmp(e, "0") != 0;
    }
    if (!enabled) return;

    unsigned n;
    if (fn == 0x25570) n = __atomic_add_fetch(&count_25570, 1, __ATOMIC_RELAXED);
    else if (fn == 0x25630) n = __atomic_add_fetch(&count_25630, 1, __ATOMIC_RELAXED);
    else return;

    uint64_t gret = 0;
    uint32_t flag = 0;
    if (guest_sp < LIFT_GUEST_SIZE && LIFT_GUEST_SIZE - guest_sp >= sizeof(gret))
        memcpy(&gret, base + guest_sp, sizeof(gret));
    if (LIFT_GUEST_SIZE - 0x26012b8u >= sizeof(flag))
        memcpy(&flag, base + 0x26012b8u, sizeof(flag));
    printf("SYNC_FLAG_ENTRY fn=0x%" PRIx64 " n=%u slot=%d gret=0x%" PRIx64 " value=0x%08x\n",
           fn, n, me1_current_slot(), gret, flag);
}
