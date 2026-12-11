#include <algorithm>
#include <array>
#include <bit>
#include <cassert>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <tuple>
#include <utility>
#include <vector>

#include "common/lru_cache.h"
#include "video_core/amdgpu/pixel_format.h"
#include "video_core/amdgpu/tiling.h"
#include "video_core/texture_cache/tile.h"

namespace {

#if defined(T8_TEXCACHE_OPT) && T8_TEXCACHE_OPT
struct MipLayout {
    u32 size;
    u32 pitch;
    u32 height;
    u32 offset;
};

struct ImageSpec {
    const char* name;
    AmdGpu::DataFormat data_format;
    AmdGpu::TileMode tile_mode;
    u32 width;
    u32 height;
    u32 depth;
    u32 levels;
    u32 layers;
    u32 num_samples;
    bool is_block;
    bool is_pow2;
    bool alt_tile;
};

// Reference formula matching the pre-T4317 ImageInfo::UpdateSize().
std::pair<u32, std::array<MipLayout, 16>> ComputeRefMips(const ImageSpec& spec, u32 num_bits,
                                                         AmdGpu::ArrayMode array_mode) {
    std::array<MipLayout, 16> mips_layout{};
    u32 guest_size = 0;
    for (u32 mip = 0; mip < spec.levels; ++mip) {
        u32 mip_w = spec.width >> mip;
        u32 mip_h = spec.height >> mip;
        if (spec.is_block) {
            mip_w = (mip_w + 3) / 4;
            mip_h = (mip_h + 3) / 4;
        }
        mip_w = std::max(mip_w, 1u);
        mip_h = std::max(mip_h, 1u);
        u32 mip_d = std::max(spec.depth >> mip, 1u);
        u32 thickness = 1;

        if (spec.is_pow2) {
            mip_w = std::bit_ceil(mip_w);
            mip_h = std::bit_ceil(mip_h);
            mip_d = std::bit_ceil(mip_d);
        }

        auto& mip_info = mips_layout[mip];
        switch (array_mode) {
        case AmdGpu::ArrayMode::ArrayLinearAligned: {
            std::tie(mip_info.pitch, mip_info.height, mip_info.size) =
                VideoCore::ImageSizeLinearAligned(mip_w, mip_h, num_bits, spec.num_samples);
            break;
        }
        case AmdGpu::ArrayMode::Array1DTiledThick:
            thickness = 4;
            mip_d += (-mip_d) & (thickness - 1);
            [[fallthrough]];
        case AmdGpu::ArrayMode::Array1DTiledThin1: {
            std::tie(mip_info.pitch, mip_info.height, mip_info.size) =
                VideoCore::ImageSizeMicroTiled(mip_w, mip_h, thickness, num_bits, spec.num_samples);
            break;
        }
        case AmdGpu::ArrayMode::Array2DTiledThick:
            thickness = 4;
            mip_d += (-mip_d) & (thickness - 1);
            [[fallthrough]];
        case AmdGpu::ArrayMode::Array2DTiledThin1: {
            assert(!spec.is_block);
            std::tie(mip_info.pitch, mip_info.height, mip_info.size) =
                VideoCore::ImageSizeMacroTiled(mip_w, mip_h, thickness, num_bits, spec.num_samples,
                                               spec.tile_mode, mip, spec.alt_tile);
            break;
        }
        default:
            assert(false && "Unsupported array mode");
        }
        if (spec.is_block) {
            mip_info.pitch = std::max(mip_info.pitch * 4, 32u);
            mip_info.height = std::max(mip_info.height * 4, 32u);
        }
        mip_info.size *= mip_d * spec.layers;
        mip_info.offset = guest_size;
        guest_size += mip_info.size;
    }
    return {guest_size, mips_layout};
}

// Optimized T8_TEXCACHE_OPT=1 path matching ImageInfo::UpdateSize().
std::pair<u32, std::array<MipLayout, 16>> ComputeOptMips(const ImageSpec& spec) {
#if defined(T8_TEXCACHE_OPT) && T8_TEXCACHE_OPT
    const AmdGpu::ArrayMode array_mode = AmdGpu::GetArrayModeConstexpr(spec.tile_mode);
    const u32 num_bits = AmdGpu::NumBitsPerBlockConstexpr(spec.data_format);
#else
    const AmdGpu::ArrayMode array_mode = AmdGpu::ArrayMode::Array1DTiledThin1;
    const u32 num_bits = 32;
    (void)spec;
#endif
    std::array<MipLayout, 16> mips_layout{};
    u32 offset = 0;
    const u32 levels = spec.levels;
    const u32 layers = spec.layers;
    const bool is_block = spec.is_block;
    const bool is_pow2 = spec.is_pow2;
    for (u32 mip = 0; mip < levels; ++mip) {
        u32 mip_w = spec.width >> mip;
        u32 mip_h = spec.height >> mip;
        if (is_block) {
            mip_w = (mip_w + 3) >> 2;
            mip_h = (mip_h + 3) >> 2;
        }
        mip_w = std::max(mip_w, 1u);
        mip_h = std::max(mip_h, 1u);
        u32 mip_d = std::max(spec.depth >> mip, 1u);
        u32 thickness = 1;

        if (is_pow2) {
            mip_w = std::bit_ceil(mip_w);
            mip_h = std::bit_ceil(mip_h);
            mip_d = std::bit_ceil(mip_d);
        }

        u32 mip_pitch = 0;
        u32 mip_height = 0;
        size_t mip_size = 0;
        switch (array_mode) {
        case AmdGpu::ArrayMode::ArrayLinearAligned: {
            std::tie(mip_pitch, mip_height, mip_size) =
                VideoCore::ImageSizeLinearAligned(mip_w, mip_h, num_bits, spec.num_samples);
            break;
        }
        case AmdGpu::ArrayMode::Array1DTiledThick:
            thickness = 4;
            mip_d += (-mip_d) & (thickness - 1);
            [[fallthrough]];
        case AmdGpu::ArrayMode::Array1DTiledThin1: {
            std::tie(mip_pitch, mip_height, mip_size) =
                VideoCore::ImageSizeMicroTiled(mip_w, mip_h, thickness, num_bits, spec.num_samples);
            break;
        }
        case AmdGpu::ArrayMode::Array2DTiledThick:
            thickness = 4;
            mip_d += (-mip_d) & (thickness - 1);
            [[fallthrough]];
        case AmdGpu::ArrayMode::Array2DTiledThin1: {
            assert(!is_block);
            std::tie(mip_pitch, mip_height, mip_size) =
                VideoCore::ImageSizeMacroTiled(mip_w, mip_h, thickness, num_bits, spec.num_samples,
                                               spec.tile_mode, mip, spec.alt_tile);
            break;
        }
        default:
            assert(false && "Unsupported array mode");
        }
        if (is_block) {
            mip_pitch = std::max(mip_pitch * 4, 32u);
            mip_height = std::max(mip_height * 4, 32u);
        }
        const u32 total_mip_size = static_cast<u32>(mip_size) * mip_d * layers;
        mips_layout[mip] = MipLayout{total_mip_size, mip_pitch, mip_height, offset};
        offset += total_mip_size;
    }
    return {offset, mips_layout};
}
#endif

void TestLruCache() {
    Common::LeastRecentlyUsedCache<u32, u64> lru;

    // Insert 4 items with increasing ticks.
    const size_t id0 = lru.Insert(100, 10);
    const size_t id1 = lru.Insert(101, 20);
    const size_t id2 = lru.Insert(102, 30);
    const size_t id3 = lru.Insert(103, 40);

    // Touch id0 to tick 50 (moves to tail), ignore older tick on id1.
    lru.Touch(id0, 50);
    lru.Touch(id1, 15);
    // Touch tail id0 again (no-op detach/attach).
    lru.Touch(id0, 60);

    // Order should now be: id1(20), id2(30), id3(40), id0(60).
    std::vector<u32> seen;
    lru.ForEachItemBelow(35, [&](u32 v) { seen.push_back(v); });
    assert((seen == std::vector<u32>{101, 102}));

#if defined(T8_TEXCACHE_OPT) && T8_TEXCACHE_OPT
    // Early stop with bool callback (fixed invoke_result_t in T8_TEXCACHE_OPT=1).
    seen.clear();
    lru.ForEachItemBelow(100, [&](u32 v) -> bool {
        seen.push_back(v);
        return v == 102;
    });
    assert((seen == std::vector<u32>{101, 102}));
#endif

    // Free id1 and id3, then insert two new items (must reuse freed slots without leaks).
    lru.Free(id1);
    lru.Free(id3);
    const size_t id4 = lru.Insert(104, 70);
    const size_t id5 = lru.Insert(105, 80);
    assert((id4 == id3 || id4 == id1));
    assert((id5 == id3 || id5 == id1) && id5 != id4);

    // Free inside ForEachItemBelow.
    seen.clear();
    lru.ForEachItemBelow(65, [&](u32 v) {
        seen.push_back(v);
        if (v == 102) {
            lru.Free(id2);
        }
    });
    assert((seen == std::vector<u32>{102, 100}));

    // Remaining: id0(60), id4(70), id5(80).
    seen.clear();
    lru.ForEachItemBelow(100, [&](u32 v) { seen.push_back(v); });
    assert((seen == std::vector<u32>{100, 104, 105}));
}

#if defined(T8_TEXCACHE_OPT) && T8_TEXCACHE_OPT
void TestImageInfoMips() {
    const std::array<ImageSpec, 6> specs = {{
        {"BC1", AmdGpu::DataFormat::FormatBc1, AmdGpu::TileMode::Thin1DThin, 512, 512, 1, 8, 1, 1,
         true, false, false},
        {"BC3", AmdGpu::DataFormat::FormatBc3, AmdGpu::TileMode::Thin1DThin, 1024, 512, 1, 9, 2, 1,
         true, true, false},
        {"BC5", AmdGpu::DataFormat::FormatBc5, AmdGpu::TileMode::DisplayLinearAligned, 256, 256, 1,
         6, 1, 1, true, false, false},
        {"BC7", AmdGpu::DataFormat::FormatBc7, AmdGpu::TileMode::Thick1DThick, 256, 256, 8, 5, 1, 1,
         true, false, false},
        {"RGBA8", AmdGpu::DataFormat::Format8_8_8_8, AmdGpu::TileMode::Display2DThin, 1920, 1080, 1,
         4, 1, 1, false, false, false},
        {"D32S8", AmdGpu::DataFormat::Format32, AmdGpu::TileMode::Depth2DThin64, 1280, 720, 1, 1, 1,
         1, false, false, false},
    }};

    const std::array<std::pair<u32, AmdGpu::ArrayMode>, 6> ref_params = {{
        {64, AmdGpu::ArrayMode::Array1DTiledThin1},
        {128, AmdGpu::ArrayMode::Array1DTiledThin1},
        {128, AmdGpu::ArrayMode::ArrayLinearAligned},
        {128, AmdGpu::ArrayMode::Array1DTiledThick},
        {32, AmdGpu::ArrayMode::Array2DTiledThin1},
        {32, AmdGpu::ArrayMode::Array2DTiledThin1},
    }};

    for (size_t i = 0; i < specs.size(); ++i) {
        const auto [ref_total, ref_mips] =
            ComputeRefMips(specs[i], ref_params[i].first, ref_params[i].second);
        const auto [opt_total, opt_mips] = ComputeOptMips(specs[i]);
        assert(ref_total == opt_total);
        for (u32 m = 0; m < specs[i].levels; ++m) {
            assert(ref_mips[m].size == opt_mips[m].size);
            assert(ref_mips[m].pitch == opt_mips[m].pitch);
            assert(ref_mips[m].height == opt_mips[m].height);
            assert(ref_mips[m].offset == opt_mips[m].offset);
        }
    }
}
#endif

} // namespace

int main() {
    TestLruCache();
#if defined(T8_TEXCACHE_OPT) && T8_TEXCACHE_OPT
    TestImageInfoMips();
#endif
    std::printf("test_lru_imageinfo OK\n");
    return 0;
}
