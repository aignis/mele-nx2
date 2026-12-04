// SPDX-License-Identifier: GPL-3.0-or-later
#pragma once
#include "hle_reentry.h"
namespace lift_cpp {
// T2873's dispatcher shares the historical GuestContext type. CALL/RET and
// instruction effects belong to generated code; this adapter only schedules
// one instruction. Its default fail(PC) must be bound to explicit rejection.
inline bool dispatch_emitted(Executor &e,GuestContext &c,void (*dispatch)(GuestContext *)) {
 if(&c!=&e.context || !dispatch)Executor::reject("emitted context/dispatcher",c.rip);
 e.tick();dispatch(&c);return true;
}
}
