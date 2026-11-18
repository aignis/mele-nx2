/* Contract test for the virtual-pad mailbox (P-D41).
 *
 * Sets the injected button mask through me1_pad_set_buttons() and verifies what
 * scePadRead returns through the same HLE dispatcher the runtime uses. The four
 * states are: neutral, CROSS+UP (0x4010), CIRCLE+DOWN (0x2040) and release (0).
 *
 * Build/run with tests/test_pad_input.py (it compiles this file with libc_shims.c).
 */
#include <stdint.h>
#include <stdio.h>
#include <string.h>

uint8_t guest[96u * 1024u * 1024u];

extern uint64_t hle_dispatch(const char *name, const uint64_t *a);
extern void me1_pad_set_buttons(uint32_t mask);
extern uint32_t me1_pad_get_buttons(void);

#define PAD_DATA_OFF 0x100u

static uint64_t pad_read(uint32_t *buttons) {
    uint64_t a[16] = {0};
    a[5] = 1;               /* RDI: pad handle */
    a[4] = PAD_DATA_OFF;    /* RSI: ScePadData* */
    uint64_t ret = hle_dispatch("scePadRead", a);
    *buttons = *(uint32_t *)(void *)(guest + PAD_DATA_OFF);
    return ret;
}

static int check(const char *name, uint32_t mask) {
    me1_pad_set_buttons(mask);
    if (me1_pad_get_buttons() != mask) {
        printf("%s: FAIL (mailbox readback)\n", name);
        return 0;
    }
    uint32_t buttons = 0;
    uint64_t ret = pad_read(&buttons);
    const uint8_t *d = guest + PAD_DATA_OFF;
    int ok = ret == 1 && buttons == mask &&
             d[4] == 0x80 && d[5] == 0x80 && d[6] == 0x80 && d[7] == 0x80 &&
             d[76] == 1;
    printf("%s: %s (ret=%llu buttons=0x%08x)\n", name, ok ? "PASS" : "FAIL",
           (unsigned long long)ret, buttons);
    return ok;
}

int main(void) {
    static const struct { const char *name; uint32_t mask; } cases[] = {
        {"neutral", 0x0000u},
        {"cross+up", 0x4010u},
        {"circle+down", 0x2040u},
        {"release", 0x0000u},
    };
    int failures = 0;
    memset(guest + PAD_DATA_OFF, 0xcc, 128);
    for (unsigned i = 0; i < sizeof cases / sizeof cases[0]; i++) {
        if (!check(cases[i].name, cases[i].mask)) failures++;
    }
    printf("pad-contract: %s\n", failures ? "FAIL" : "PASS");
    return failures ? 1 : 0;
}
