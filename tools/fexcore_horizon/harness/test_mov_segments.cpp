// SPDX-License-Identifier: MIT
#include "mov_segments.h"

int main() {
  using namespace MovHarness;
  CPUState Initial {}, Live {};
  memcpy(&Live, &Initial, sizeof(Live)); // ContextImpl::CreateThread
  if (ValidSegments(Live)) return 1;
  InitSegments(Live);
  if (!ValidSegments(Live)) return 2;
  Live.segment_arrays[0] = Initial.private_gdt;
  if (ValidSegments(Live)) return 3;
  Live.segment_arrays[0] = Live.private_gdt;
  Live.cs_idx |= 4; // LDT instead of GDT
  if (ValidSegments(Live)) return 4;
  Live.cs_idx = CodeSelector;
  Live.private_gdt[CPUState::DEFAULT_USER_CS].L = 0;
  return ValidSegments(Live) ? 5 : 0;
}
