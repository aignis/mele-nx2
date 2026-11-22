// The same package reader and exact candidate archive, under hosrun. No Vulkan
// or compilation.
#include "../../../renderer/replay/sha256.h"
#include "../../../renderer/replay/shader_package.h"
#include "../../../renderer/replay/work_profile.h"
#include <algorithm>
#include <array>
#include <chrono>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <fstream>
#include <gcn_recompiler.h>
#include <iomanip>
#include <iostream>
#include <memory>
#include <sstream>
#include <stdexcept>
#include <string>
#include <switch.h>
#include <vector>
int main() {
  fsdevMountSdmc();
  freopen("sdmc:/package-result.txt", "w", stdout);
  setvbuf(stdout, nullptr, _IONBF, 0);
  try {
    g_shader_package.loaded = true;
    g_shader_package.load("sdmc:/shaders.me1spk");
    g_shader_package.inspect(true);
    size_t checked = 0;
    for (const auto &e : g_shader_package.entries) {
      char err[512]{};
      gcn_shader *s = nullptr;
      if (gcn_shader_deserialize(e.blob.data(), e.blob.size(), 0, &s, err,
                                 sizeof err) != GCN_OK)
        throw std::runtime_error(err);
      std::unique_ptr<gcn_shader, decltype(&gcn_shader_destroy)> hold(
          s, gcn_shader_destroy);
      void *data = nullptr;
      size_t size = 0;
      if (gcn_shader_serialize(s, &data, &size) != GCN_OK)
        throw std::runtime_error("reserialize failed");
      std::unique_ptr<void, decltype(&gcn_free)> bytes(data, gcn_free);
      if (size != e.blob.size() || memcmp(data, e.blob.data(), size))
        throw std::runtime_error("ABI roundtrip differs");
      size_t words = 0;
      const auto *spv = gcn_shader_spirv(s, &words);
      gcn_shader_info info{};
      gcn_shader_get_info(s, &info);
      if (!spv || !words)
        throw std::runtime_error("empty SPIR-V");
      printf("ROUNDTRIP %zu words=%zu buffers=%u images=%u samplers=%u\n",
             checked++, words, info.num_buffers, info.num_images,
             info.num_samplers);
    }
    printf("AARCH64_PACKAGE_PASS entries=%zu gcn_compile=0\n", checked);
    return 0;
  } catch (const std::exception &e) {
    printf("AARCH64_PACKAGE_FAIL %s\n", e.what());
    return 1;
  }
}
