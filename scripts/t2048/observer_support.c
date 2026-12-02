#define _GNU_SOURCE
#include <stdint.h>
#include <stdio.h>
#include <unistd.h>
#include <sys/syscall.h>
/* Thor observer only: old global HLE/lookup aggregates are not available in F1. */
void t1964_cut(const char *phase){
 dprintf(1,"T2048_PHASE phase=%s native_tid=%ld hle_scope=current_native_thread global_hle=unavailable global_lookup=unavailable\n",phase?phase:"-",(long)syscall(SYS_gettid));
}
