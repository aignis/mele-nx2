from pathlib import Path


ROOT = Path("V:/masseffect/me1-sw2/out/t2118-ir-contract/candidate")


def replace_once(path: Path, old: str, new: str, expected: int = 1) -> None:
    text = path.read_text()
    count = text.count(old)
    if count == 0 and new in text:
        return
    if count != expected:
        raise SystemExit(f"{path}: expected {expected} replacements, found {count}")
    path.write_text(text.replace(old, new))


resource = ROOT / "shader_recompiler/resource.h"
replace_once(
    resource,
    """    SharpLocation post_op_tsharp_dw3_off{};

    constexpr AmdGpu::Sampler GetSharp(const auto& info) const noexcept {
        AmdGpu::Sampler sampler{};
        sharp_fetch.Fetch(info.flattened_ud_buf.data(), &sampler);
""",
    """    SharpLocation post_op_tsharp_dw3_off{};

    constexpr bool HasValidPostOpLocation(std::size_t flattened_bufsize_dw) const noexcept {
        return post_op != SharpFetchPostOp::DisableAnisoIfSingleLod ||
               post_op_tsharp_dw3_off < flattened_bufsize_dw;
    }

    constexpr AmdGpu::Sampler GetSharp(const auto& info) const noexcept {
        if (!HasValidPostOpLocation(info.flattened_ud_buf.size())) {
            return {};
        }
        AmdGpu::Sampler sampler{};
        if (!sharp_fetch.Fetch(info.flattened_ud_buf.data(), &sampler)) {
            return {};
        }
""",
)
replace_once(
    resource,
    """};
using SamplerResourceList = boost::container::static_vector<SamplerResource, NUM_SAMPLERS>;
""",
    """};
using SamplerResourceList = boost::container::static_vector<SamplerResource, NUM_SAMPLERS>;

inline bool ValidateSamplerPostOpLocations(const SamplerResourceList& samplers,
                                           u32 flattened_bufsize_dw) noexcept {
    for (const auto& sampler : samplers) {
        if (!sampler.HasValidPostOpLocation(flattened_bufsize_dw)) {
            return false;
        }
    }
    return true;
}
""",
)

serializer = ROOT / "video_core/renderer_vulkan/vk_pipeline_serialization.cpp"
replace_once(
    serializer,
    """    return srt_info.Deserialize(ar);
}""",
    """    if (!srt_info.Deserialize(ar)) {
        return false;
    }
    return ValidateSamplerPostOpLocations(samplers, srt_info.flattened_bufsize_dw);
}""",
    expected=2,
)

print("T2145 sampler serializer boundary applied")
