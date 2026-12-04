// T2893 comparison ABI. Count guest instructions, including resumed partial blocks.
#pragma once
#include "machine.h"
// Stop before callback 0x300000 and sentinel 0x1234cafe. Never consume more than quota.
// Zero quota must preserve context and guest memory. Return consumed instructions.
extern "C" uint64_t candidate_budget(GuestContext*, uint64_t quota);
extern "C" void t2893_write(uint64_t address, const void* value, size_t size);
// Call at each actual dispatcher entry (not each guest instruction).
extern "C" void t2893_dispatch();
