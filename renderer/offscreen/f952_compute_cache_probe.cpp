// SPDX-License-Identifier: GPL-2.0-or-later
// seq96 through the coherent Liverpool/Rasterizer/BufferCache/PipelineCache
// closure.
#ifdef __SWITCH__
#define u128 nx_u128
#include <switch.h>
#undef u128
#endif
#include "core/debug_state.h"
#include "f952_compute_fixture.h"
#include "f952_compute_validation.h"
#include "video_core/amdgpu/liverpool.h"
#include "video_core/amdgpu/pm4_cmds.h"
#include "video_core/renderer_vulkan/vk_instance.h"
#include "video_core/renderer_vulkan/vk_rasterizer.h"
#include "video_core/renderer_vulkan/vk_scheduler.h"
#include <cstring>
#include <exception>
#include <vk_mem_alloc.h>
struct RequestReader {
  Reader r;
  explicit RequestReader(const char *p) : r(p) {}
  std::string str() {
    auto n = r.get<u32>();
    if (n > 4096)
      throw std::runtime_error("request string");
    std::string s(n, '\0');
    r.take(s.data(), n);
    return s;
  }
  AmdGpu::ComputeProgram cs() {
    str();
    str();
    str();
    str();
    if (r.get<u32>() != 6 || r.get<u32>() != 5)
      throw std::runtime_error("request stages");
    r.get<u32>();
    auto n = r.get<u32>();
    if (n != AmdGpu::Regs::NumRegs)
      throw std::runtime_error("request registers");
    auto regs = std::make_unique<AmdGpu::Regs>();
    r.take(regs->reg_array.data(), n * 4);
    return regs->cs_program;
  }
};
int main(int argc, char **argv) {
#ifdef __SWITCH__
  fsdevMountSdmc();
  if (!freopen("sdmc:/ME1-CACHE-F952.txt", "w", stdout))
    return 3;
  if (!freopen("sdmc:/ME1-CACHE-F952-driver.txt", "w", stderr))
    return 3;
  const char *package = "sdmc:/ME1-GCN-F952-resources.bin";
  const char *code = "sdmc:/ME1-CACHE-F952-program.bin";
  const char *request = "sdmc:/ME1-CACHE-F952-request.me1req";
  const char *output = "sdmc:/ME1-CACHE-F952-output.bin";
#else
  if (argc != 4) {
    puts("usage: cache-gpu resources.bin program.bin request.me1req");
    return 2;
  }
  const char *package = argv[1];
  const char *code = argv[2];
  const char *request = argv[3];
  const char *output = "cache-output.bin";
#endif
  setvbuf(stdout, nullptr, _IONBF, 0);
  try {
    printf("CACHE_BEGIN build=E3-F952-CACHE-WIP-v1 translation_on_target=1 "
           "guest_domain_bits=32 GC=0 live_CPU_mutation=0\n");
    {
      std::ifstream file(request, std::ios::binary | std::ios::ate);
      auto n = file.tellg();
      if (!file || n < 0 || n > 4 * 1024 * 1024)
        throw std::runtime_error("request extent");
      std::vector<u8> bytes(static_cast<size_t>(n));
      file.seekg(0);
      file.read(reinterpret_cast<char *>(bytes.data()), bytes.size());
      if (!file || E3::Digest(bytes) != "7a9bca98b2e096dc4a65fd576d7d2e1c08f04a"
                                        "c0b00156344ba894825d10e60a")
        throw std::runtime_error("request fixture hash");
    }
    RequestReader req(request);
    auto cs = req.cs();
    const auto address = cs.Address<u64>();
    Fixture fixture(package, code, address);
    auto &guest = *fixture.guest;
    if (std::getenv("ME1_CACHE_MUTATE_SOURCE")) {
      (*fixture.source)[0] ^= 1;
      guest.CheckFrozen();
    }
    if (std::getenv("ME1_CACHE_CROSS_DOMAIN")) {
      u8 v[4];
      guest.Read(0xfffffffe, v, 4);
    }
    if (std::getenv("ME1_CACHE_PREMATURE_READ"))
      guest.Result();
    if (cs.num_thread_x.full != 64 || cs.num_thread_y.full != 1 ||
        cs.num_thread_z.full != 1)
      throw std::runtime_error("workgroup fixture");
    {
      Vulkan::Instance instance(std::getenv("ME1_VALIDATE_GPU") != nullptr,
                                false);
      printf(
          "CACHE_DEVICE subgroup_real=%u subgroup64_supported=%u device=%s\n",
          instance.SubgroupSize(), instance.IsSubgroupSize64Supported(),
          instance.GetPhysicalDevice().getProperties().deviceName.data());
      Vulkan::Scheduler scheduler(instance);
      auto liverpool = std::make_unique<AmdGpu::Liverpool>();
      liverpool->ReserveCopyBufferSpace();
      {
        Vulkan::Rasterizer raster(instance, scheduler, liverpool.get());
        struct Detach {
          AmdGpu::Liverpool *p;
          ~Detach() { p->BindRasterizer(nullptr); }
        } detach{liverpool.get()};
        for (auto [a, n] : guest.MappedRanges())
          raster.MapMemory(a, n);
        std::vector<u32> commands;
        const u32 count = sizeof(cs) / 4;
        commands.push_back(
            AmdGpu::PM4Type3Header(AmdGpu::PM4ItOpcode::SetShReg, count,
                                   AmdGpu::PM4ShaderType::ShaderCompute)
                .raw);
        commands.push_back(0x200);
        auto p = reinterpret_cast<const u32 *>(&cs);
        commands.insert(commands.end(), p, p + count);
        commands.push_back(
            AmdGpu::PM4Type3Header(AmdGpu::PM4ItOpcode::DispatchDirect, 3,
                                   AmdGpu::PM4ShaderType::ShaderCompute)
                .raw);
        commands.insert(
            commands.end(),
            {32640, 1, 1, std::getenv("ME1_CACHE_SKIP_DISPATCH") ? 0u : 1u});
        guest.CheckFrozen();
        liverpool->SubmitGfx(commands, {});
        liverpool->WaitGpuIdle();
        std::exception_ptr failure;
        liverpool->SendCommand<true>([&] {
          try {
            raster.Finish();
            guest.DispatchFenceReached();
            guest.AuthorizeDownload();
            if (!raster.ReadMemory(E3::FrozenGuest::Output,
                                   E3::FrozenGuest::Bytes))
              throw std::runtime_error("ReadMemory rejected");
          } catch (...) {
            failure = std::current_exception();
          }
        });
        if (failure)
          std::rethrow_exception(failure);
        auto result = guest.Result();
        if (result != *fixture.source)
          throw std::runtime_error("full A/B mismatch");
        if (guest.dispatches != 1 || DebugState.dispatches != 1 ||
            guest.binds != 1 || guest.obtains != 3 || guest.compiles != 1)
          throw std::runtime_error("upstream path counter gate");
        std::ofstream out(output, std::ios::binary);
        out.write(reinterpret_cast<const char *>(result.data()), result.size());
        out.close();
        if (!out)
          throw std::runtime_error("readback write");
        VmaTotalStatistics stats{};
        vmaCalculateStatistics(instance.GetAllocator(), &stats);
        printf("CACHE_RESULT bytes=%zu sha256=%s AB_equal=1 dispatches=%llu "
               "binds=%llu obtains=%llu compiles=%llu writes=%llu\n",
               result.size(), E3::Digest(result).c_str(),
               (unsigned long long)guest.dispatches.load(),
               (unsigned long long)guest.binds.load(),
               (unsigned long long)guest.obtains.load(),
               (unsigned long long)guest.compiles.load(),
               (unsigned long long)guest.writes.load());
        printf("VMA_STATS blocks=%u allocations=%u allocation_bytes=%llu "
               "block_bytes=%llu\n",
               stats.total.statistics.blockCount,
               stats.total.statistics.allocationCount,
               (unsigned long long)stats.total.statistics.allocationBytes,
               (unsigned long long)stats.total.statistics.blockBytes);
        liverpool->SendCommand<true>([&] { raster.Finish(); });
        liverpool->BindRasterizer(nullptr);
      }
      liverpool.reset();
      scheduler.Finish();
    }
    E3::guest = nullptr;
    puts("CACHE_BACKEND_CLOSED");
    printf("VALIDATION enabled=%u errors=%llu\n",
           unsigned(std::getenv("ME1_VALIDATE_GPU") != nullptr),
           E3::validation_errors.load());
    if (E3::validation_errors)
      throw std::runtime_error(
          "Vulkan validation error including backend close");
    puts("CACHE_PASS");
    fflush(stdout);
    fflush(stderr);
    return 0;
  } catch (const std::exception &e) {
    printf("CACHE_FAIL %s\n", e.what());
    fflush(stdout);
    fflush(stderr);
    return 1;
  }
}
