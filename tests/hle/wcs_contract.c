/* Contract test for the bounded wcs* shims (wcslen, wcscpy, wcsncpy, wcsstr, wcscat).
 *
 * Calls the shims through the same HLE dispatcher the runtime uses and checks the
 * ordinary results plus the wcsncpy rule that a count larger than the guest window is
 * rejected before it is scaled to bytes (returns 0, destination untouched).
 *
 * Build/run with tests/test_wcs_bounds.py (it compiles this file with libc_shims.c).
 */
#include <stdint.h>
#include <stdio.h>
#include <string.h>

uint8_t guest[96u * 1024u * 1024u];

extern uint64_t hle_dispatch(const char *name, const uint64_t *a);

#define SRC 0x1000u
#define DST 0x2000u
#define NEEDLE 0x3000u

static void put_w(uint64_t off, const char *s) {
    uint16_t *p = (uint16_t *)(void *)(guest + off);
    size_t i = 0;
    for (; s[i]; i++) p[i] = (uint16_t)(unsigned char)s[i];
    p[i] = 0;
}

static int eq_w(uint64_t off, const char *s) {
    const uint16_t *p = (const uint16_t *)(void *)(guest + off);
    size_t i = 0;
    for (; s[i]; i++) if (p[i] != (uint16_t)(unsigned char)s[i]) return 0;
    return p[i] == 0;
}

static uint64_t call(const char *name, uint64_t rdi, uint64_t rsi, uint64_t rdx) {
    uint64_t a[18] = {0};
    a[5] = rdi; a[4] = rsi; a[3] = rdx;
    return hle_dispatch(name, a);
}

static int report(const char *name, int ok) {
    printf("%s: %s\n", name, ok ? "PASS" : "FAIL");
    return ok;
}

int main(void) {
    int ok = 1;
    put_w(SRC, "Mass Effect");

    ok &= report("wcslen", call("wcslen", SRC, 0, 0) == 11);

    memset(guest + DST, 0x55, 64);
    ok &= report("wcscpy", call("wcscpy", DST, SRC, 0) == DST && eq_w(DST, "Mass Effect"));

    memset(guest + DST, 0x55, 64);
    uint64_t r = call("wcsncpy", DST, SRC, 16);
    const uint16_t *d = (const uint16_t *)(void *)(guest + DST);
    ok &= report("wcsncpy-pad", r == DST && eq_w(DST, "Mass Effect") && d[15] == 0 &&
                                    guest[DST + 32] == 0x55);

    memset(guest + DST, 0x55, 64);
    r = call("wcsncpy", DST, SRC, 4);
    ok &= report("wcsncpy-trunc", r == DST && d[0] == 'M' && d[3] == 's' && d[4] == 0x5555);

    memset(guest + DST, 0x55, 64);
    r = call("wcsncpy", DST, SRC, 0x7fffffffffffffffull);
    ok &= report("wcsncpy-huge", r == 0 && d[0] == 0x5555);

    put_w(NEEDLE, "Eff");
    ok &= report("wcsstr-hit", call("wcsstr", SRC, NEEDLE, 0) == SRC + 5 * 2);
    put_w(NEEDLE, "Effx");
    ok &= report("wcsstr-miss", call("wcsstr", SRC, NEEDLE, 0) == 0);

    put_w(DST, "Mass ");
    put_w(NEEDLE, "Effect");
    ok &= report("wcscat", call("wcscat", DST, NEEDLE, 0) == DST && eq_w(DST, "Mass Effect"));

    printf("wcs-contract: %s\n", ok ? "PASS" : "FAIL");
    return ok ? 0 : 1;
}
