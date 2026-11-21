# Code copied from shadPS4

Files in this directory are copied unchanged from https://github.com/shadps4-emu/shadPS4 (branch `main`, fetched 2026-11-21),
Copyright shadPS4 Emulator Project, **GPL-2.0-or-later**; each keeps its SPDX header. The project is GPL, so they are used as they are.

| file | origin | used by |
|---|---|---|
| `video_core/renderer_vulkan/liverpool_to_vk.{h,cpp}` | `src/video_core/renderer_vulkan/` | `../shadps4_formats.cpp` (GNM data/number format -> VkFormat table, component mapping, sampler/blend/depth enum maps) |
| `common/number_utils.{h,cpp}` | `src/common/` | link dependency of liverpool_to_vk (colour clear values) |
| `common/half.hpp` | https://github.com/ROCm/half (shadPS4's `externals/half`, MIT) | number_utils |

Not from shadPS4 (local shim): `video_core/renderer_vulkan/vk_common.h` (just Vulkan-Hpp without exceptions/dispatch).
The remaining headers (`video_core/amdgpu/*`, `common/assert.h`, `common/types.h`, magic_enum, fmt) come from the vendored recompiler,
`third_party/shadps4_shader`. Build: `scripts/build-me1-replay.ps1` compiles these as C++23 objects and links them into `me1_replay`.
