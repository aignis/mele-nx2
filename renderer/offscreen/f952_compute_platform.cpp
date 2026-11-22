// SPDX-License-Identifier: GPL-2.0-or-later
// Platform diagnostics and disabled persistent-cache hooks for a bounded
// fixture.
#include "common/path_util.h"
#include "common/thread.h"
#include "core/emulator_settings.h"
#include "core/libraries/gnmdriver/gnmdriver.h"
#include "core/libraries/kernel/process.h"
#include "core/libraries/kernel/time.h"
#include "video_core/renderdoc.h"
#include "video_core/renderer_vulkan/vk_pipeline_serialization.h"
namespace Common {
void SetCurrentThreadName(const char *) {}
} // namespace Common
namespace Libraries::Kernel {
s32 PS4_SYSV_ABI sceKernelIsNeoMode() { return false; }
u64 PS4_SYSV_ABI sceKernelGetTscFrequency() {
  throw std::runtime_error("guest timestamp outside compute cut");
}
u64 PS4_SYSV_ABI sceKernelReadTsc() {
  throw std::runtime_error("guest timestamp outside compute cut");
}
} // namespace Libraries::Kernel
namespace Libraries::GnmDriver {
u32 PS4_SYSV_ABI sceGnmGetGpuCoreClockFrequency() {
  throw std::runtime_error("guest timestamp outside compute cut");
}
} // namespace Libraries::GnmDriver
namespace VideoCore {
void StartCapture() {}
void EndCapture() {}
} // namespace VideoCore
namespace Vulkan {
void PipelineCache::WarmUp() {
  if (EmulatorSettings.IsPipelineCacheEnabled())
    throw std::runtime_error("persistent cache not configured");
}
void RegisterPipelineData(const ComputePipelineKey &,
                          ComputePipeline::SerializationSupport &) {}
void RegisterPipelineData(const GraphicsPipelineKey &, u64,
                          GraphicsPipeline::SerializationSupport &) {}
void RegisterShaderMeta(const Shader::Info &,
                        const std::optional<Shader::Gcn::FetchShaderData> &,
                        const Shader::StageSpecialization &, size_t, size_t) {}
void RegisterShaderBinary(std::vector<u32> &&, u64, size_t) {}
} // namespace Vulkan

namespace Common::FS {
std::string GetUserPathString(PathType p) {
  if (p != PathType::LogDir)
    throw std::runtime_error("unexpected path request in compute cut");
  return std::filesystem::current_path().string();
}
} // namespace Common::FS
