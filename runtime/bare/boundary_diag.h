// SPDX-License-Identifier: GPL-2.0-or-later
#ifndef LIFT_BOUNDARY_DIAG_H
#define LIFT_BOUNDARY_DIAG_H
#include <stdint.h>
#define LIFT_BOUNDARY_SLOTS 64
// Layout shared with the publisher. All accesses concurrent with it are atomic.
typedef union { struct { uint64_t seq,tag,context,x18,pc,lr,gsp,gfs,base,tp,nzcv,reserved[5]; }; uint64_t words[16]; } LiftBoundary;
extern LiftBoundary lift_boundary_records[LIFT_BOUNDARY_SLOTS];
extern uint64_t lift_boundary_next;
int lift_boundary_snapshot(unsigned index, LiftBoundary *out);
// Single sampler owner, one report per process; frames may start at zero.
int lift_boundary_stalled(uint64_t ms,uint64_t frames);
#endif
