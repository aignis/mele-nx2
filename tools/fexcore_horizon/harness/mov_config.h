// SPDX-License-Identifier: MIT
#pragma once

#include <FEXCore/Config/Config.h>

namespace MovHarness {
// Core configuration of the mov.asm run. ReloadMetaLayer() calls Meta->Load(), which rebuilds the meta layer from the
// loaded layers and DISCARDS every Config::Set() made before it (FEX's TestHarnessRunner also sets after the reload).
// A Set() placed before the reload leaves Is64BitMode=false: the decoder still sees 64-bit code (it follows CS.L) but
// Arm64Emitter picks the x32 static register file (R0-R7 + PF/AF), so R8-R15 have no host register and are never
// spilled to State.gregs. mov.asm then ends with R15=0.
inline void ConfigureCore() {
  FEXCore::Config::Initialize();
  FEXCore::Config::Load();
  FEXCore::Config::ReloadMetaLayer();
  FEXCore::Config::Set(FEXCore::Config::CONFIG_IS64BIT_MODE, "1");
  FEXCore::Config::Set(FEXCore::Config::CONFIG_SMCCHECKS, "none"); // SMC is not supported on Horizon (no write faults)
}

// What CreateNewContext() will read.
inline bool ValidCore() {
  return FEXCore::Config::Get_IS64BIT_MODE()() && FEXCore::Config::Get_SMCCHECKS()() == FEXCore::Config::CONFIG_SMC_NONE;
}
} // namespace MovHarness
