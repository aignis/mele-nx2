#include <stdint.h>
#include <stdlib.h>
#include "lift_sync.h"
uint64_t lift_vc_memory_write_acquire(uint64_t a,uint64_t n){(void)a;if(lift_sync_depth||(!n||n>4098))abort();return 1;}
void lift_vc_memory_write_release(uint64_t t){if(lift_sync_depth||t!=1)abort();}
