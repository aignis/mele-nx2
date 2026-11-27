// SPDX-License-Identifier: GPL-3.0-or-later
#include "t488_present_slots.h"
#include <cassert>
#include <vector>
int main() {
 T488::PresentSlots s; std::vector<uint64_t> waited;
 auto wait=[&](uint64_t t){waited.push_back(t);};
 int hud[2]={0,0}, output[2]={0,0};
 for (unsigned n=0;n<6;++n) {
  auto slot=s.Slot(); assert(slot==n%2); s.Acquire(wait);
  if(n>=2) { assert(waited.back()==n-1); assert(hud[slot]==int(n-1)); assert(output[slot]==int(n-1)); }
  hud[slot]=output[slot]=n+1; s.Submitted(n+1); s.Presented();
 }
 assert(waited.size()==4); assert(!T488::RequiresFinish(2,false));
 assert(T488::RequiresFinish(1,false)); assert(T488::RequiresFinish(2,true));
 s.Drained(); s.Acquire(wait); assert(waited.size()==4);
}
