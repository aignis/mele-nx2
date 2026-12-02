#include "recomp_runtime.h"

void recomp_register_guest_modules(void);

void recomp_init_dispatch_chunk_0(void);

void recomp_init_dispatch_table(void) {
    recomp_init_dispatch_chunk_0();
    recomp_register_guest_modules();
}
