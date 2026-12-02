// SPDX-FileCopyrightText: Copyright 2026 shadPS4 Emulator Project
// SPDX-License-Identifier: GPL-2.0-or-later

#pragma once

#include <filesystem>

namespace Core {

// Replays the first graphics submission from the ME1FRAME capture format used
// by the me1-sw2 runtime. This path intentionally bypasses ELF loading and
// feeds the existing Liverpool/Vulkan stack directly.
int RunMe1FrameCapture(const std::filesystem::path& path);

} // namespace Core
