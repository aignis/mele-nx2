/* SPDX-License-Identifier: GPL-2.0-or-later */
#include <stdio.h>
#include <stdlib.h>
#include "lift_sync.h"
#include "hle_call.h"
#include "lift_hle_io.h"
static _Thread_local const char *last_name;
void __real_abort(void);
void __wrap_abort(void) {
 fprintf(stderr,"T670_ABORT name=%s depth=%u rank=%u\n",last_name,
         lift_sync_depth,lift_sync_depth?lift_sync_stack[lift_sync_depth-1]->rank:0);
 __real_abort();
}
/* These unrelated subsystems are not exercised by the Audio3d contract. */
int me1_math_dispatch_frame(const char *n,const uint64_t *a,uint64_t *v,uint64_t z,LiftHleResult *r) {
 (void)n;(void)a;(void)v;(void)z;(void)r;return 0;
}
int me1_gnm_dispatch(const char *n,const uint64_t *a,uint64_t *r) {
 (void)n;(void)a;(void)r;return 0;
}
void me1_memcpy_note(uint64_t n){(void)n;}
void me1_heapwatch_memcpy(uint64_t d,uint64_t s,uint64_t n){(void)d;(void)s;(void)n;abort();}
void *recomp_lookup_guest(uint64_t x){(void)x;abort();}
uint64_t call_guest_cb(void *f,uint64_t a,uint64_t b,uint64_t c,uint64_t d,uint64_t e,uint64_t g) {
 (void)f;(void)a;(void)b;(void)c;(void)d;(void)e;(void)g;abort();
}
/* Run the existing PCM/queue/error suite through the public dispatcher, rather
 * than directly entering me1_io_hle and bypassing its service-lock selection. */
static int dispatch(const char *n,const uint64_t *a,uint8_t *g,uint64_t size,uint64_t *ret) {
 (void)g;(void)size;last_name=n;lift_sync_assert_unlocked();
 *ret=hle_dispatch(n,a);lift_sync_assert_unlocked();return 1;
}
#define me1_io_hle dispatch
