/* SPDX-License-Identifier: MIT */
#include "lift_sync.h"
#ifdef LIFT_SYNC_CHECKS
_Thread_local unsigned lift_sync_depth;
_Thread_local const LiftMutex *lift_sync_stack[16];
#endif
