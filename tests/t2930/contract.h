// Test-only candidate interface. No guest registry is implemented here.
#pragma once
#include "emitted_step.h"
namespace atexit_contract {
constexpr uint64_t first=0x771910, second=0x1753e10;
struct Candidate {
 uint64_t (*register_guest)(lift_cpp::Executor&,uint64_t);
 void (*normal_exit)(lift_cpp::Executor&);
};
// Future drain code can reuse this invocation path without casting guest PCs to host pointers.
void invoke_guest(lift_cpp::Executor&,uint64_t);
int check(lift_cpp::Executor&,const Candidate&);
}
