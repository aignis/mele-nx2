// Isolated check of the 0175/0179 contract: two shaders that differ only in pgm_hash must
// produce the same FUNCTIONAL signature (bindings/flatbuf/semantic info) while the exact
// specialization still accepts the reuse. The pair is built from a real refreshed request:
// compile 0463, serialize it, patch only the serialized pgm_hash and deserialize at the same
// address. The old signature (whole gcn_shader_info, including pgm_hash/code_addr) differs;
// the functional signature (pgm_hash/code_addr zeroed) is equal.
#include <algorithm>
#include <array>
#include <chrono>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <fstream>
#include <iomanip>
#include <iostream>
#include <limits>
#include <memory>
#include <sstream>
#include <stdexcept>
#include <string>
#include <vector>
#include <gcn_recompiler.h>
#if defined(_WIN32)
#define NOMINMAX
#include <windows.h>
#endif
#include "../../../renderer/replay/work_profile.h"
#include "../../../renderer/replay/sha256.h"
#include "../../../renderer/replay/shader_package.h"
#include "../../../renderer/replay/pm4_alloc_probe.h"
#include "../../../renderer/replay/capture.h"

static int fails;
#define CHECK(c, msg) do { if (!(c)) { printf("FAIL %s\n", msg); ++fails; } } while (0)

int main(int argc, char** argv) {
    if (argc < 2) { printf("usage: %s <refreshed-request.me1req>\n", argv[0]); return 2; }
    try {
        CapturedShaderRequest req(argv[1]);
        gcn_profile profile{}; gcn_runtime_info runtime{};
        auto d = req.desc(profile, runtime);
        char err[2048]{};
        gcn_shader* s0raw = nullptr;
        if (gcn_compile(&d, &s0raw, err, sizeof err) != GCN_OK) throw std::runtime_error(err);
        std::unique_ptr<gcn_shader, decltype(&gcn_shader_destroy)> s0(s0raw, gcn_shader_destroy);
        req.check(s0.get(), d);  // the refreshed request's own reference

        void* blobraw = nullptr; size_t blobsize = 0;
        if (gcn_shader_serialize(s0.get(), &blobraw, &blobsize) != GCN_OK) throw std::runtime_error("serialize");
        std::unique_ptr<void, decltype(&gcn_free)> blobhold(blobraw, gcn_free);
        std::vector<uint8_t> blob(static_cast<uint8_t*>(blobraw), static_cast<uint8_t*>(blobraw) + blobsize);
        gcn_shader_info i0{}; gcn_shader_get_info(s0.get(), &i0);
        printf("BASE code_addr=0x%llx pgm_hash=0x%llx blob=%zu\n",
               (unsigned long long)i0.code_addr, (unsigned long long)i0.pgm_hash, blobsize);

        // Same blob at the same address: control, both signatures must match.
        gcn_shader* ctlraw = nullptr;
        CHECK(gcn_shader_deserialize(blob.data(), blob.size(), d.code_addr, &ctlraw, err, sizeof err) == GCN_OK,
              "control deserialize");
        std::unique_ptr<gcn_shader, decltype(&gcn_shader_destroy)> ctl(ctlraw, gcn_shader_destroy);
        const auto old_ctl = ShaderRequestProbe::resources(ctl.get(), d);
        const auto new_ctl = ShaderRequestProbe::functional_resources(ctl.get(), d);
        const auto old_s0 = ShaderRequestProbe::resources(s0.get(), d);
        const auto new_s0 = ShaderRequestProbe::functional_resources(s0.get(), d);
        CHECK(old_ctl.first == old_s0.first && old_ctl.second == old_s0.second, "old signature control equal");
        CHECK(new_ctl.first == new_s0.first && new_ctl.second == new_s0.second, "functional signature control equal");

        // Patch the serialized pgm_hash and deserialize at the SAME address.
        const uint64_t h1 = i0.pgm_hash ^ 0x9e3779b97f4a7c15ull;
        std::unique_ptr<gcn_shader, decltype(&gcn_shader_destroy)> s1(nullptr, gcn_shader_destroy);
        size_t patched_off = SIZE_MAX;
        for (size_t off = 0; off + 8 <= blob.size() && !s1; ++off) {
            if (std::memcmp(blob.data() + off, &i0.pgm_hash, 8) != 0) continue;
            std::vector<uint8_t> trial = blob;
            std::memcpy(trial.data() + off, &h1, 8);
            gcn_shader* t = nullptr;
            if (gcn_shader_deserialize(trial.data(), trial.size(), d.code_addr, &t, err, sizeof err) == GCN_OK) {
                gcn_shader_info ti{}; gcn_shader_get_info(t, &ti);
                if (ti.pgm_hash == h1) { s1.reset(t); patched_off = off; }
                else gcn_shader_destroy(t);
            }
        }
        CHECK(s1 != nullptr, "pgm_hash patched and deserialized");
        if (!s1) { printf("RESULT FAIL\n"); return 1; }
        gcn_shader_info i1{}; gcn_shader_get_info(s1.get(), &i1);
        printf("PATCHED code_addr=0x%llx pgm_hash=0x%llx offset=%zu\n",
               (unsigned long long)i1.code_addr, (unsigned long long)i1.pgm_hash, patched_off);
        CHECK(i1.code_addr == i0.code_addr, "same current address");
        CHECK(i1.pgm_hash != i0.pgm_hash, "pgm_hash differs");

        const bool compatible = gcn_shader_is_compatible(s1.get(), d.user_data, d.runtime, d.read_guest, d.read_ctx);
        CHECK(compatible, "exact specialization accepts the metadata-only difference");
        const auto old_s1 = ShaderRequestProbe::resources(s1.get(), d);
        const auto new_s1 = ShaderRequestProbe::functional_resources(s1.get(), d);
        printf("OLD_REF resources=%s flat=%s\n", old_s0.first.c_str(), old_s0.second.c_str());
        printf("OLD_SEL resources=%s flat=%s\n", old_s1.first.c_str(), old_s1.second.c_str());
        printf("FUN_REF resources=%s flat=%s\n", new_s0.first.c_str(), new_s0.second.c_str());
        printf("FUN_SEL resources=%s flat=%s\n", new_s1.first.c_str(), new_s1.second.c_str());
        const bool old_diff = old_s0.first != old_s1.first || old_s0.second != old_s1.second;
        const bool new_same = new_s0.first == new_s1.first && new_s0.second == new_s1.second;
        CHECK(old_diff, "old signature detects the pgm_hash difference (reproduces 0179 failure)");
        CHECK(new_same, "functional signature ignores pgm_hash/code_addr");
        printf("%s functional_signature old_differs=%d new_equal=%d compatible=%d\n",
               fails ? "FAIL" : "PASS", old_diff, new_same, compatible);
        return fails ? 1 : 0;
    } catch (const std::exception& e) {
        printf("EXCEPTION %s\n", e.what());
        return 2;
    }
}
