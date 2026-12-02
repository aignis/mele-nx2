#include "recomp_runtime.h"

extern void fn_0x7b330(GuestContext *ctx);

void recomp_init_dispatch_chunk_0(void) {
    recomp_register_fn(0x7b330ULL, fn_0x7b330);
}
