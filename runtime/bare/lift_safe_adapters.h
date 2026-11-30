// SPDX-License-Identifier: GPL-2.0-or-later
#pragma once
#include "lift_safe_dispatch.h"
#include <stdio.h>
void lift_safe_profiler_event(void *,const LiftSafeFrame *,unsigned kind);
int lift_safe_terminal_publish(const LiftSafeState *,FILE *);
