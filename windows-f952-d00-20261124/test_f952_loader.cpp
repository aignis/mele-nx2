#include "f952_abi_adapter.hpp"

#include <cassert>
#include <cstring>
#include <iostream>
#include <stdexcept>
#include <string>
#include <vector>

namespace {

// Helper to synthesize a minimal valid SPIR-V instruction stream for unit/negative testing
// of inspect_spirv_module() and match_f952_bindings().
struct SpvBuilder {
    std::vector<uint32_t> words;
    uint32_t next_id = 1;

    SpvBuilder() {
        words = {0x07230203u, 0x00010500u, 0u, 0u, 0u};
    }
    void emit(uint16_t op, const std::vector<uint32_t>& ops) {
        words.push_back((static_cast<uint32_t>(ops.size() + 1) << 16) | op);
        for (uint32_t w : ops) words.push_back(w);
    }
    std::vector<uint32_t> finish() {
        words[3] = next_id;
        return words;
    }
};

// Build a synthetic SPIR-V module declaring:
//   binding 0: StorageBuffer
//   binding 1: StorageBuffer
//   binding 2: SampledImage (2D, sampled_type, format=0)
//   binding 3: StorageImage (2D, sampled_type, storage_img_fmt)
//   binding 4: Sampler
std::vector<uint32_t> make_synthetic_spv(bool use_float_img, uint32_t storage_img_fmt) {
    SpvBuilder b;
    const uint32_t id_u32 = b.next_id++;
    const uint32_t id_f32 = b.next_id++;
    const uint32_t id_struct = b.next_id++;
    const uint32_t id_ptr_ssbo = b.next_id++;
    const uint32_t id_simg = b.next_id++;
    const uint32_t id_ptr_simg = b.next_id++;
    const uint32_t id_stimg = b.next_id++;
    const uint32_t id_ptr_stimg = b.next_id++;
    const uint32_t id_samp = b.next_id++;
    const uint32_t id_ptr_samp = b.next_id++;

    const uint32_t v_b0 = b.next_id++;
    const uint32_t v_b1 = b.next_id++;
    const uint32_t v_b2 = b.next_id++;
    const uint32_t v_b3 = b.next_id++;
    const uint32_t v_b4 = b.next_id++;

    // Decorations (DescriptorSet=0, Binding=0..4)
    auto dec_bind = [&](uint32_t var_id, uint32_t binding) {
        b.emit(71, {var_id, 34, 0});
        b.emit(71, {var_id, 33, binding});
    };
    dec_bind(v_b0, 0);
    dec_bind(v_b1, 1);
    dec_bind(v_b2, 2);
    dec_bind(v_b3, 3);
    dec_bind(v_b4, 4);

    b.emit(21, {id_u32, 32, 0}); // OpTypeInt 32 0
    b.emit(22, {id_f32, 32});    // OpTypeFloat 32
    b.emit(30, {id_struct, id_u32}); // OpTypeStruct
    b.emit(32, {id_ptr_ssbo, 12, id_struct}); // StorageBuffer ptr

    const uint32_t sampled_ty = use_float_img ? id_f32 : id_u32;
    b.emit(25, {id_simg, sampled_ty, 1, 0, 0, 0, 1, 0}); // SampledImage 2D Unknown
    b.emit(32, {id_ptr_simg, 0, id_simg});
    b.emit(25, {id_stimg, sampled_ty, 1, 0, 0, 0, 2, storage_img_fmt}); // StorageImage 2D
    b.emit(32, {id_ptr_stimg, 0, id_stimg});
    b.emit(26, {id_samp});
    b.emit(32, {id_ptr_samp, 0, id_samp});

    b.emit(59, {id_ptr_ssbo, v_b0, 12});
    b.emit(59, {id_ptr_ssbo, v_b1, 12});
    b.emit(59, {id_ptr_simg, v_b2, 0});
    b.emit(59, {id_ptr_stimg, v_b3, 0});
    b.emit(59, {id_ptr_samp, v_b4, 0});
    return b.finish();
}

f952::BankResourceCatalog make_d00_like_catalog() {
    f952::BankResourceCatalog cat;
    // Deliberately put catalog entries in DIFFERENT order than metadata bindings to prove non-ordinal matching!
    cat.buffers.push_back({0x58a59b00ull, 146880ull, f952::AccessMode::ReadWrite, "RAW", 0x58a59b00ull, 0ull, 0u, reinterpret_cast<VkBuffer>(0x1002)});
    cat.buffers.push_back({0x4f200000ull, 1152ull,   f952::AccessMode::Read,      "RAW", 0x4f200000ull, 0ull, 4u, reinterpret_cast<VkBuffer>(0x1001)});
    cat.images.push_back({0x583a0700ull, 4700160ull, 4700160ull, f952::AccessMode::ReadWrite, "R8_UINT", 2880, 1632, 2880, 1, 4, 13,
                          reinterpret_cast<VkImage>(0x2002), reinterpret_cast<VkImageView>(0x3002), VK_FORMAT_R32G32B32A32_UINT});
    cat.images.push_back({0x56e3ae00ull, 4700160ull, 4700160ull, f952::AccessMode::Read,      "R8_UINT", 2880, 1632, 2880, 1, 4, 13,
                          reinterpret_cast<VkImage>(0x2001), reinterpret_cast<VkImageView>(0x3001), VK_FORMAT_R32G32B32A32_UINT});
    cat.samplers.push_back({f952::AccessMode::Read, "SAMPLER", reinterpret_cast<VkSampler>(0x4001)});
    return cat;
}

const std::string kValidMetadata = R"({
  "push_data": {
    "size_bytes": 120,
    "ud_regs_offset": 16,
    "buf_offsets_offset": 80,
    "ud_mask": "0x0025"
  },
  "runtime_info": {
    "code_addr": "0x56e34800",
    "subgroup_size": 32,
    "workgroup_size": [64, 1, 1]
  },
  "bindings": [
    {"spirv_binding": 0, "kind": "storage_buffer", "guest_va": "0x4f200000", "size_bytes": 1152,   "access": "read",       "format": "raw",     "buffer_slot": 0},
    {"spirv_binding": 1, "kind": "storage_buffer", "guest_va": "0x58a59b00", "size_bytes": 146880, "access": "read_write", "format": "raw",     "buffer_slot": 1},
    {"spirv_binding": 2, "kind": "sampled_image",  "guest_va": "0x56e3ae00", "size_bytes": 4700160,"access": "read",       "format": "R8_UINT", "width": 2880, "height": 1632, "pitch": 2880},
    {"spirv_binding": 3, "kind": "storage_image",  "guest_va": "0x583a0700", "size_bytes": 4700160,"access": "write",      "format": "R8_UINT", "width": 2880, "height": 1632, "pitch": 2880},
    {"spirv_binding": 4, "kind": "sampler",        "guest_va": 0,            "size_bytes": 0,      "access": "read",       "format": "sampler"}
  ]
})";

template <typename Fn>
void expect_throws(const char* name, Fn&& fn, const std::string& needle) {
    try {
        fn();
    } catch (const std::exception& e) {
        const std::string msg = e.what();
        if (msg.find(needle) == std::string::npos) {
            throw std::runtime_error(std::string(name) + ": threw unexpected error: " + msg);
        }
        std::cout << "PASS_NEGATIVE " << name << " -> " << msg << "\n";
        return;
    }
    throw std::runtime_error(std::string(name) + ": expected exception containing '" + needle + "' but succeeded");
}

} // namespace

int main() {
    try {
        // Test 1: Native f952 PushData layout & PushUd bitmask packing + buf_offsets
        {
            std::array<uint32_t, f952::kNumUserDataRegs> ud{};
            for (uint32_t i = 0; i < 16; ++i) ud[i] = 0xA0000000u + i;
            // ud_mask = 0x0025 => bits 0, 2, 5
            const f952::PushData push = f952::build_f952_push_data(ud, 0x0025u, {{0u, 4u}, {1u, 12u}});
            if (sizeof(push) != 120) throw std::runtime_error("PushData size != 120");
            if (push.xoffset != 0.0f || push.yoffset != 0.0f || push.xscale != 1.0f || push.yscale != 1.0f)
                throw std::runtime_error("PushData viewport header mismatch");
            if (push.ud_regs[0] != 0xA0000000u || push.ud_regs[1] != 0xA0000002u ||
                push.ud_regs[2] != 0xA0000005u || push.ud_regs[3] != 0u)
                throw std::runtime_error("PushData PushUd packing mismatch");
            if (push.buf_offsets[0] != 4u || push.buf_offsets[1] != 12u || push.buf_offsets[2] != 0u)
                throw std::runtime_error("PushData buf_offsets mismatch");
            // Verify raw byte offsets directly
            uint8_t raw[sizeof(f952::PushData)]{};
            std::memcpy(raw, &push, sizeof(raw));
            uint32_t ud0 = 0;
            std::memcpy(&ud0, raw + 16, 4);
            if (ud0 != 0xA0000000u || raw[80] != 4u || raw[81] != 12u)
                throw std::runtime_error("PushData raw byte layout mismatch");
            std::cout << "PASS_UNIT push_data_native_layout_120B\n";
        }

        // Test 2: Non-ordinal matching by (guest_va, size_bytes, access, format) + SPIR-V Unknown/u32 -> RGBA32_UINT
        {
            const auto meta = f952::parse_f952_metadata(kValidMetadata);
            const auto spv = make_synthetic_spv(false, 0u); // u32 + Unknown
            const auto spv_info = f952::inspect_spirv_module(spv);
            const auto cat = make_d00_like_catalog();
            const auto matched = f952::match_f952_bindings(meta, spv_info, cat);
            if (matched.size() != 5) throw std::runtime_error("expected 5 matched bindings");
            if (matched[0].buffer->vk_buffer != reinterpret_cast<VkBuffer>(0x1001) || matched[0].buffer->residual != 4u)
                throw std::runtime_error("binding 0 did not match by guest_va (possible ordinal bug)");
            if (matched[1].buffer->vk_buffer != reinterpret_cast<VkBuffer>(0x1002))
                throw std::runtime_error("binding 1 did not match by guest_va");
            if (matched[2].image->vk_view != reinterpret_cast<VkImageView>(0x3001))
                throw std::runtime_error("binding 2 sampled image did not match by guest_va");
            if (matched[3].image->vk_view != reinterpret_cast<VkImageView>(0x3002))
                throw std::runtime_error("binding 3 storage image did not match by guest_va");
            if (matched[3].image_decision->strategy != f952::ImageViewStrategy::WidenedRgba32Uint)
                throw std::runtime_error("expected WidenedRgba32Uint for Unknown+u32");
            std::cout << "PASS_UNIT non_ordinal_guest_va_match_and_widened_view\n";
        }

        // Test 3: Explicit SPIR-V R8ui (39) image format selects NativeFormat R8_UINT
        {
            const auto meta = f952::parse_f952_metadata(kValidMetadata);
            const auto spv = make_synthetic_spv(false, f952::kSpvImageFormatR8ui); // u32 + R8ui (39)
            const auto spv_info = f952::inspect_spirv_module(spv);
            const auto cat = make_d00_like_catalog();
            const auto matched = f952::match_f952_bindings(meta, spv_info, cat);
            if (matched[3].image_decision->strategy != f952::ImageViewStrategy::NativeFormat ||
                matched[3].image_decision->vk_format != VK_FORMAT_R8_UINT) {
                throw std::runtime_error("expected NativeFormat R8_UINT for explicit R8ui SPIR-V");
            }
            std::cout << "PASS_UNIT explicit_spirv_r8ui_selects_native_view\n";
        }

        // Test 4: Explicit SPIR-V Rgba32ui (30) image format selects WidenedRgba32Uint
        {
            const auto meta = f952::parse_f952_metadata(kValidMetadata);
            const auto spv = make_synthetic_spv(false, f952::kSpvImageFormatRgba32ui); // u32 + Rgba32ui (30)
            const auto spv_info = f952::inspect_spirv_module(spv);
            const auto cat = make_d00_like_catalog();
            const auto matched = f952::match_f952_bindings(meta, spv_info, cat);
            if (matched[3].image_decision->strategy != f952::ImageViewStrategy::WidenedRgba32Uint ||
                matched[3].image_decision->vk_format != VK_FORMAT_R32G32B32A32_UINT) {
                throw std::runtime_error("expected WidenedRgba32Uint for explicit Rgba32ui (30) SPIR-V");
            }
            std::cout << "PASS_UNIT explicit_spirv_rgba32ui_30_selects_widened_view\n";
        }

        // Negative 1: Wrong guest_va rejected (never falls back to ordinal)
        expect_throws("reject_missing_guest_va", [&]() {
            std::string bad = kValidMetadata;
            bad.replace(bad.find("0x4f200000"), 10, "0x4f200010");
            const auto meta = f952::parse_f952_metadata(bad);
            const auto spv_info = f952::inspect_spirv_module(make_synthetic_spv(false, 0u));
            (void)f952::match_f952_bindings(meta, spv_info, make_d00_like_catalog());
        }, "missing buffer binding");

        // Negative 2: Ambiguous duplicate guest_va with distinct backing rejected
        expect_throws("reject_ambiguous_buffer", [&]() {
            const auto meta = f952::parse_f952_metadata(kValidMetadata);
            const auto spv_info = f952::inspect_spirv_module(make_synthetic_spv(false, 0u));
            auto cat = make_d00_like_catalog();
            cat.buffers.push_back({0x4f200000ull, 1152ull, f952::AccessMode::Read, "RAW", 0x4f200000ull, 16ull, 0u,
                                   reinterpret_cast<VkBuffer>(0x9999)});
            (void)f952::match_f952_bindings(meta, spv_info, cat);
        }, "ambiguous buffer binding");

        // Negative 3: Incompatible access (write requested against read-only buffer) rejected
        expect_throws("reject_incompatible_access", [&]() {
            std::string bad = kValidMetadata;
            const size_t p = bad.find("\"read\"");
            bad.replace(p, 6, "\"write\"");
            const auto meta = f952::parse_f952_metadata(bad);
            const auto spv_info = f952::inspect_spirv_module(make_synthetic_spv(false, 0u));
            (void)f952::match_f952_bindings(meta, spv_info, make_d00_like_catalog());
        }, "missing buffer binding");

        // Negative 4: Incompatible image format in metadata (RG8_UINT vs bank R8_UINT) rejected
        expect_throws("reject_incompatible_metadata_format", [&]() {
            std::string bad = kValidMetadata;
            bad.replace(bad.find("R8_UINT"), 7, "RG8_UINT");
            const auto meta = f952::parse_f952_metadata(bad);
            const auto spv_info = f952::inspect_spirv_module(make_synthetic_spv(false, 0u));
            (void)f952::match_f952_bindings(meta, spv_info, make_d00_like_catalog());
        }, "missing image binding");

        // Negative 5: Incompatible SPIR-V SampledType (f32 shader vs UINT bank image) rejected
        expect_throws("reject_incompatible_spirv_sampled_type", [&]() {
            const auto meta = f952::parse_f952_metadata(kValidMetadata);
            const auto spv_info = f952::inspect_spirv_module(make_synthetic_spv(true, 0u)); // f32!
            (void)f952::match_f952_bindings(meta, spv_info, make_d00_like_catalog());
        }, "SampledType mismatch");

        // Negative 6: Incompatible explicit SPIR-V ImageFormat (Rg8ui vs bank R8_UINT) rejected
        expect_throws("reject_incompatible_spirv_image_format", [&]() {
            const auto meta = f952::parse_f952_metadata(kValidMetadata);
            const auto spv_info = f952::inspect_spirv_module(make_synthetic_spv(false, 37u)); // Rg8ui!
            (void)f952::match_f952_bindings(meta, spv_info, make_d00_like_catalog());
        }, "SPIR-V declares Rg8ui");

        // Negative 7: Residual >= 256 rejected in PushData::AddOffset
        expect_throws("reject_push_offset_overflow", [&]() {
            std::array<uint32_t, f952::kNumUserDataRegs> ud{};
            (void)f952::build_f952_push_data(ud, 0x1u, {{0u, 256u}});
        }, "residual >= 256");

        // Negative 8: Official SPIR-V ImageFormat 14 (R16, NOT Rgba32ui) rejected
        expect_throws("reject_spirv_image_format_14_r16", [&]() {
            const auto meta = f952::parse_f952_metadata(kValidMetadata);
            const auto spv_info = f952::inspect_spirv_module(make_synthetic_spv(false, 14u));
            (void)f952::match_f952_bindings(meta, spv_info, make_d00_like_catalog());
        }, "ImageFormat=R16 (14)");

        // Negative 9: Official SPIR-V ImageFormat 16 (Rgba16Snorm, NOT Rgba8ui) rejected
        expect_throws("reject_spirv_image_format_16_rgba16snorm", [&]() {
            const auto meta = f952::parse_f952_metadata(kValidMetadata);
            const auto spv_info = f952::inspect_spirv_module(make_synthetic_spv(false, 16u));
            (void)f952::match_f952_bindings(meta, spv_info, make_d00_like_catalog());
        }, "ImageFormat=Rgba16Snorm (16)");

        // Negative 10: Official SPIR-V ImageFormat 17 (Rg16Snorm, NOT R32ui) rejected
        expect_throws("reject_spirv_image_format_17_rg16snorm", [&]() {
            const auto meta = f952::parse_f952_metadata(kValidMetadata);
            const auto spv_info = f952::inspect_spirv_module(make_synthetic_spv(false, 17u));
            (void)f952::match_f952_bindings(meta, spv_info, make_d00_like_catalog());
        }, "ImageFormat=Rg16Snorm (17)");

        // Negative 11: Missing explicit buffer_slot rejected (no JSON-order fallback)
        expect_throws("reject_missing_buffer_slot", [&]() {
            std::string bad = kValidMetadata;
            const std::string needle = R"(,     "buffer_slot": 0)";
            const size_t pos = bad.find(needle);
            if (pos == std::string::npos) throw std::runtime_error("test fixture error");
            bad.erase(pos, needle.size());
            (void)f952::parse_f952_metadata(bad);
        }, "missing required explicit 'buffer_slot'");

        // Negative 12: Duplicate buffer_slot in metadata rejected
        expect_throws("reject_duplicate_metadata_buffer_slot", [&]() {
            std::string bad = kValidMetadata;
            const std::string needle = R"("buffer_slot": 1)";
            const size_t pos = bad.find(needle);
            if (pos == std::string::npos) throw std::runtime_error("test fixture error");
            bad.replace(pos, needle.size(), R"("buffer_slot": 0)");
            (void)f952::parse_f952_metadata(bad);
        }, "duplicate buffer_slot: 0");

        // Negative 13: Duplicate buffer_slot with distinct residuals in build_f952_push_data rejected
        expect_throws("reject_duplicate_push_buffer_slot_distinct_residuals", [&]() {
            std::array<uint32_t, f952::kNumUserDataRegs> ud{};
            (void)f952::build_f952_push_data(ud, 0x1u, {{2u, 4u}, {2u, 12u}});
        }, "duplicate buffer_slot 2");

        std::cout << "ALL_F952_LOADER_TESTS_PASS (17/17)\n";
        return 0;
    } catch (const std::exception& e) {
        std::cerr << "TEST_FAIL: " << e.what() << "\n";
        return 1;
    }
}
