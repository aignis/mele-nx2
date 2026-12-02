#include <stdint.h>
#include <stdio.h>
#include <string.h>
/* sw_libc_shims provides the strong guest pad mailbox; T1926's existing
 * ME1_PAD_SCRIPT is combined with that mailbox by the pinned IO provider. */
const char *host_game_root(const char *fallback) {
    (void)fallback;
    return "/data/local/tmp/me1-bank/game/";
}
/* Save data has its own namespace. This initial CPU/HLE runner deliberately
 * refuses persistence until the133 PSF/C++ provider has a Linux counterpart. */
const char *t1931_savedata_root(void) {
    return "/data/local/tmp/me1-t1931-savedata/";
}
int t1931_save_hle(const char *name, const uint64_t *a, uint8_t *g,
                  uint64_t size, uint64_t *ret) {
    (void)a; (void)g; (void)size;
    if (strncmp(name,"sceSaveData",11)) return 0;
    static int reported;
    if (!reported++) fprintf(stderr,"T1931_SAVE_UNAVAILABLE root=%s reason=Linux_PSF_provider_absent\n",t1931_savedata_root());
    *ret=0x809f000bu;
    return 1;
}
