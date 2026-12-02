// Negative boundary: upstream sampler post-op index is outside the flattened buffer.
#include <cstdio>
#include <vector>
#include "shader_recompiler/resource.h"
int main(){
 struct Info {std::vector<u32> flattened_ud_buf=std::vector<u32>(16,0);} info;
 Shader::SamplerResource sampler{};sampler.sharp_fetch.immediates.fill(0xffffffffu);
 sampler.post_op=Shader::SharpFetchPostOp::DisableAnisoIfSingleLod;
 sampler.post_op_tsharp_dw3_off=16;
 const auto result=sampler.GetSharp(info);std::printf("%llu\n",(unsigned long long)result.raw0);
}
