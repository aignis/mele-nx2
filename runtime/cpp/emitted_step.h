// SPDX-License-Identifier: GPL-3.0-or-later
#pragma once
#include "hle_reentry.h"
namespace lift_cpp {
// Single-instruction entry. CALL/RET and instruction effects belong to generated
// code; its default fail(PC) must be bound to explicit rejection.
inline bool dispatch_emitted(Executor &e,GuestContext &c,void (*dispatch)(GuestContext *)) {
 if(&c!=&e.context || !dispatch)Executor::reject("emitted context/dispatcher",c.rip);
 e.tick();dispatch(&c);return true;
}
// Budgeted entry: the generated block must stop within the offered instruction
// budget and return its actual guest instruction count, including an early
// CALL/RET exit. A terminal entry may return zero without consuming quota.
inline bool dispatch_emitted(Executor &e,GuestContext &c,
                             uint64_t (*dispatch)(GuestContext *,uint64_t)) {
 if(&c!=&e.context || !dispatch)Executor::reject("emitted context/dispatcher",c.rip);
 // Preserve tick()'s HLE callback exemption, counting actual skipped guest
 // instructions rather than one dispatch. Use the existing unsigned counter's
 // remaining capacity as the finite callback budget.
 const bool exempt=e.hle_depth!=0;
 const uint64_t budget=exempt?uint64_t(~0u)-e.skipped_hle:e.quota;
 if(!budget)Executor::reject(exempt?"skipped instruction count exhausted":"quota exhausted",c.rip);
 const uint64_t consumed=dispatch(&c,budget);
 if(consumed>budget)Executor::reject("emitted instruction count exceeds budget",c.rip);
 if(exempt)e.skipped_hle+=static_cast<unsigned>(consumed);
 else e.quota-=static_cast<unsigned>(consumed);
 return true;
}
}
