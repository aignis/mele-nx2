// SPDX-License-Identifier: MIT
#pragma once

#include <FEXCore/Core/CoreState.h>

namespace MovHarness {
using FEXCore::Core::CPUState;
constexpr uint16_t CodeSelector = CPUState::DEFAULT_USER_CS << 3;

// Follow FEX CodeSizeValidation's 64-bit setup, using the live frame's own GDT.
inline void InitSegments(CPUState& State) {
  State.segment_arrays[CPUState::SEGMENT_ARRAY_INDEX_GDT] = State.private_gdt;
  State.segment_arrays[CPUState::SEGMENT_ARRAY_INDEX_LDT] = State.private_gdt;
  State.cs_idx = CodeSelector;
  auto* CS = CPUState::GetSegmentFromIndex(State, State.cs_idx);
  CPUState::SetGDTBase(CS, 0);
  CPUState::SetGDTLimit(CS, 0xfffff);
  CS->L = 1;
  CS->D = 0;
  CS->Type = 0xa; // executable, readable
  CS->S = 1;
  CS->P = 1;
  CS->DPL = 3;
  CS->G = 1;
  State.cs_cached = CPUState::CalculateGDTBase(*CS);
}

inline bool ValidSegments(CPUState& State) {
  static_assert(CPUState::DEFAULT_USER_CS < sizeof(State.private_gdt) / sizeof(State.private_gdt[0]));
  if (State.segment_arrays[CPUState::SEGMENT_ARRAY_INDEX_GDT] != State.private_gdt ||
      State.cs_idx != CodeSelector) {
    return false;
  }
  auto* CS = CPUState::GetSegmentFromIndex(State, State.cs_idx);
  return CS == &State.private_gdt[CPUState::DEFAULT_USER_CS] && CS->L && !CS->D &&
         CS->P && CS->S && (CS->Type & 8) && State.cs_cached == 0 && CPUState::CalculateGDTBase(*CS) == 0;
}
}
