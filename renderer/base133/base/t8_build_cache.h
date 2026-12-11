// SPDX-License-Identifier: GPL-3.0-or-later
#pragma once
#include <string>
#include <cstdint>
extern "C" const char* lift_session_build(void) __attribute__((weak));
namespace T8::Cache {
// Bump to "shared-v2" if the shader/pipeline cache format or serializer changes.
inline std::string BuildComponent(const char* /*build*/) { return "shared-v1"; }
inline bool HasBuild() { return true; }
inline std::string BuildComponent() { return "shared-v1"; }
}
