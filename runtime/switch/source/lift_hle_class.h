/* SPDX-License-Identifier: GPL-2.0-or-later */
#ifndef LIFT_HLE_CLASS_H
#define LIFT_HLE_CLASS_H
#include <string.h>
/* Conservative superset of videoout_dispatch_locked: all VideoOut and GNM
 * names retain the original execution, including unknown suffixes and errors.
 * Classification uses the final resolved name, never a prior handled result.
 * Rejection only avoids comparisons; the stage's lock/unlock still executes.
 * Heap publication/notifications and equeue broadcasts are never bypassed. */
static inline int lift_hle_may_videoout(const char *name) {
    return !name || !strncmp(name, "sceVideoOut", 11) || !strncmp(name, "sceGnm", 6);
}
#endif
