#include <cstdio>
#include <cstdlib>
#include <vector>

#include "shader_recompiler/resource.h"

namespace {
struct Info {
    std::vector<u32> flattened_ud_buf = std::vector<u32>(16, 0);
};

void Check(bool condition, const char* message) {
    if (!condition) {
        std::fprintf(stderr, "FAIL %s\n", message);
        std::abort();
    }
}
} // namespace

int main() {
    Info info;
    Shader::SamplerResource valid{};
    valid.sharp_fetch.immediates.fill(0);
    valid.sharp_fetch.offsets.fill(0);
    valid.post_op = Shader::SharpFetchPostOp::DisableAnisoIfSingleLod;
    valid.post_op_tsharp_dw3_off = 15;
    Shader::SamplerResourceList list;
    list.push_back(valid);
    Check(Shader::ValidateSamplerPostOpLocations(list, 16), "last valid index rejected");
    (void)list[0].GetSharp(info);

    list[0].post_op_tsharp_dw3_off = 16;
    Check(!Shader::ValidateSamplerPostOpLocations(list, 16), "one-past-end accepted");
    const auto rejected = list[0].GetSharp(info);
    Check(rejected.raw0 == 0, "invalid runtime metadata did not become null");

    list[0].post_op_tsharp_dw3_off = Shader::UNKNOWN_LOCATION;
    Check(!Shader::ValidateSamplerPostOpLocations(list, 16), "UNKNOWN accepted for indexed post-op");
    Check(list[0].GetSharp(info).raw0 == 0, "UNKNOWN runtime metadata did not become null");

    list[0].post_op = Shader::SharpFetchPostOp::ForceRepeatXyzClamp;
    Check(Shader::ValidateSamplerPostOpLocations(list, 16), "non-indexed post-op rejected");
    (void)list[0].GetSharp(info);

    std::puts("T2145_SAMPLER_CONTRACT_PASS valid=2 rejected=2 bound=[0,16)");
}
