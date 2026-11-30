/* SPDX-License-Identifier: GPL-2.0-or-later */
#ifndef LIFT_SAVEDATA_H
#define LIFT_SAVEDATA_H
#include <stdint.h>
/* Called before legacy shim dispatch. a[5]=RDI, a[4]=RSI, a[3]=RDX,
 * a[2]=RCX, a[10]=R8, a[11]=R9. Returns 1 if handled, 0 to retain 122.
 * Guest pointers are offsets into guest, never host pointers. */
int lift_savedata_hle(const char *name,const uint64_t *a,uint8_t *guest,uint64_t size,uint64_t *result);
/* PC only: set storage root while unmounted, before Initialize; NULL invalid.
 * Switch default sdmc:/me1/savedata; PC requires explicit temporary directory.
 * Serialized with dispatch; -1 on invalid argument or live mount/handles. */
int lift_savedata_set_root(const char *root);
#endif
