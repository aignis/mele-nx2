#ifndef E2_T4_ALLOCATION_LIMIT_H
#define E2_T4_ALLOCATION_LIMIT_H
#include <stdint.h>
static inline uint32_t e2_t4_allocation_limit(uint32_t announced) {
    return announced > 1024u ? 1024u : announced;
}
#endif
