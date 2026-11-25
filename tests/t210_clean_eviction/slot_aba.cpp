// SPDX-License-Identifier: GPL-3.0-or-later
// Actual upstream SlotVector; the payload models a candidate, not a Vulkan resource.
#include <limits>
#include <compare>
#include <iterator>
#include <new>
#include <cstdio>
#include <cstdlib>
#include "common/slot_vector.h"
struct Candidate {unsigned long long address,bytes,generation;};
int main(){
 Common::SlotVector<Candidate> slots;
 const auto old=slots.insert(Candidate{0x40002000,4096,1});
 slots.erase(old);
 const auto replacement=slots.insert(Candidate{0x40002000,4096,2});
 if(old!=replacement || slots[old].generation!=2)std::abort();
 std::puts("{\"same_slot_address_size_different_lifetime\":true,\"scope\":\"actual SlotVector, modeled payload; no live cache bug claimed\"}");
}
