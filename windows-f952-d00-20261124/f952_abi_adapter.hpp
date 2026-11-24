#pragma once

#include <algorithm>
#include <array>
#include <cctype>
#include <cstddef>
#include <cstdint>
#include <cstring>
#include <fstream>
#include <map>
#include <optional>
#include <set>
#include <sstream>
#include <stdexcept>
#include <string>
#include <tuple>
#include <utility>
#include <variant>
#include <vector>

#include <vulkan/vulkan.h>

namespace f952 {

// Exact native layout of shadPS4 f952 Shader::PushData (src/shader_recompiler/resource.h:132).
// Kept strictly separate from gcn_push_data (280 bytes) of the oracle recompiler.
static constexpr uint32_t kNumUserDataRegs = 16;
static constexpr uint32_t kNumBuffers = 40;

struct alignas(4) PushData {
    static constexpr uint32_t XOffsetIndex = 0;
    static constexpr uint32_t YOffsetIndex = 1;
    static constexpr uint32_t XScaleIndex = 2;
    static constexpr uint32_t YScaleIndex = 3;
    static constexpr uint32_t UdRegsIndex = 4;
    static constexpr uint32_t BufOffsetIndex = UdRegsIndex + kNumUserDataRegs / 4;

    float xoffset = 0.0f;
    float yoffset = 0.0f;
    float xscale = 1.0f;
    float yscale = 1.0f;
    std::array<uint32_t, kNumUserDataRegs> ud_regs{};
    std::array<uint8_t, kNumBuffers> buf_offsets{};

    void AddOffset(uint32_t binding_slot, uint32_t offset) {
        if (binding_slot >= buf_offsets.size()) {
            throw std::runtime_error("f952 PushData::AddOffset slot out of range: " +
                                     std::to_string(binding_slot));
        }
        if (offset >= 256u) {
            throw std::runtime_error("f952 PushData::AddOffset residual >= 256: " +
                                     std::to_string(offset));
        }
        buf_offsets[binding_slot] = static_cast<uint8_t>(offset);
    }
};

static_assert(sizeof(PushData) == 120, "f952 PushData must be 120 bytes");
static_assert(sizeof(PushData) <= 128, "f952 PushData must fit Vulkan 128-byte minimum");
static_assert(offsetof(PushData, xoffset) == 0);
static_assert(offsetof(PushData, yoffset) == 4);
static_assert(offsetof(PushData, xscale) == 8);
static_assert(offsetof(PushData, yscale) == 12);
static_assert(offsetof(PushData, ud_regs) == 16);
static_assert(offsetof(PushData, buf_offsets) == 80);

// -----------------------------------------------------------------------------
// Minimal strict JSON parser (no external dependencies)
// -----------------------------------------------------------------------------
struct JsonValue {
    using Object = std::map<std::string, JsonValue>;
    using Array = std::vector<JsonValue>;
    std::variant<std::nullptr_t, bool, int64_t, uint64_t, double, std::string, Array, Object> data;

    bool is_null() const { return std::holds_alternative<std::nullptr_t>(data); }
    bool is_bool() const { return std::holds_alternative<bool>(data); }
    bool is_string() const { return std::holds_alternative<std::string>(data); }
    bool is_array() const { return std::holds_alternative<Array>(data); }
    bool is_object() const { return std::holds_alternative<Object>(data); }

    bool as_bool(const char* ctx) const {
        if (!is_bool()) throw std::runtime_error(std::string("JSON expected bool for ") + ctx);
        return std::get<bool>(data);
    }
    const std::string& as_string(const char* ctx) const {
        if (!is_string()) throw std::runtime_error(std::string("JSON expected string for ") + ctx);
        return std::get<std::string>(data);
    }
    const Array& as_array(const char* ctx) const {
        if (!is_array()) throw std::runtime_error(std::string("JSON expected array for ") + ctx);
        return std::get<Array>(data);
    }
    const Object& as_object(const char* ctx) const {
        if (!is_object()) throw std::runtime_error(std::string("JSON expected object for ") + ctx);
        return std::get<Object>(data);
    }
    uint64_t as_u64(const char* ctx) const {
        if (std::holds_alternative<uint64_t>(data)) return std::get<uint64_t>(data);
        if (std::holds_alternative<int64_t>(data)) {
            int64_t v = std::get<int64_t>(data);
            if (v < 0) throw std::runtime_error(std::string("JSON negative uint for ") + ctx);
            return static_cast<uint64_t>(v);
        }
        if (std::holds_alternative<std::string>(data)) {
            const std::string& s = std::get<std::string>(data);
            if (s.empty()) throw std::runtime_error(std::string("JSON empty uint string for ") + ctx);
            size_t idx = 0;
            uint64_t v = std::stoull(s, &idx, 0);
            if (idx != s.size()) {
                throw std::runtime_error(std::string("JSON trailing chars in uint for ") + ctx + ": " + s);
            }
            return v;
        }
        throw std::runtime_error(std::string("JSON expected uint64 for ") + ctx);
    }
    uint32_t as_u32(const char* ctx) const {
        uint64_t v = as_u64(ctx);
        if (v > 0xFFFFFFFFull) {
            throw std::runtime_error(std::string("JSON uint32 overflow for ") + ctx);
        }
        return static_cast<uint32_t>(v);
    }
    const JsonValue* find(const std::string& key) const {
        if (!is_object()) return nullptr;
        const auto& obj = std::get<Object>(data);
        auto it = obj.find(key);
        return it == obj.end() ? nullptr : &it->second;
    }
};

class JsonParser {
public:
    explicit JsonParser(const std::string& src) : s_(src) {}

    JsonValue parse() {
        skip_ws();
        JsonValue v = parse_value();
        skip_ws();
        if (pos_ != s_.size()) throw std::runtime_error("JSON trailing characters");
        return v;
    }

private:
    const std::string& s_;
    size_t pos_ = 0;

    void skip_ws() {
        while (pos_ < s_.size() && std::isspace(static_cast<unsigned char>(s_[pos_]))) ++pos_;
    }
    char peek() const {
        if (pos_ >= s_.size()) throw std::runtime_error("JSON unexpected EOF");
        return s_[pos_];
    }
    char get() {
        char c = peek();
        ++pos_;
        return c;
    }
    void expect(char c) {
        if (get() != c) throw std::runtime_error(std::string("JSON expected '") + c + "'");
    }

    JsonValue parse_value() {
        skip_ws();
        char c = peek();
        if (c == '{') return parse_object();
        if (c == '[') return parse_array();
        if (c == '"') return JsonValue{parse_string()};
        if (c == 't') {
            if (s_.compare(pos_, 4, "true") != 0) throw std::runtime_error("JSON invalid token");
            pos_ += 4;
            return JsonValue{true};
        }
        if (c == 'f') {
            if (s_.compare(pos_, 5, "false") != 0) throw std::runtime_error("JSON invalid token");
            pos_ += 5;
            return JsonValue{false};
        }
        if (c == 'n') {
            if (s_.compare(pos_, 4, "null") != 0) throw std::runtime_error("JSON invalid token");
            pos_ += 4;
            return JsonValue{nullptr};
        }
        if (c == '-' || std::isdigit(static_cast<unsigned char>(c))) return parse_number();
        throw std::runtime_error(std::string("JSON unexpected char: ") + c);
    }

    JsonValue parse_object() {
        expect('{');
        JsonValue::Object obj;
        skip_ws();
        if (peek() == '}') {
            ++pos_;
            return JsonValue{std::move(obj)};
        }
        while (true) {
            skip_ws();
            std::string key = parse_string();
            skip_ws();
            expect(':');
            JsonValue val = parse_value();
            obj.emplace(std::move(key), std::move(val));
            skip_ws();
            char c = get();
            if (c == '}') break;
            if (c != ',') throw std::runtime_error("JSON expected ',' or '}'");
        }
        return JsonValue{std::move(obj)};
    }

    JsonValue parse_array() {
        expect('[');
        JsonValue::Array arr;
        skip_ws();
        if (peek() == ']') {
            ++pos_;
            return JsonValue{std::move(arr)};
        }
        while (true) {
            arr.push_back(parse_value());
            skip_ws();
            char c = get();
            if (c == ']') break;
            if (c != ',') throw std::runtime_error("JSON expected ',' or ']'");
        }
        return JsonValue{std::move(arr)};
    }

    std::string parse_string() {
        expect('"');
        std::string out;
        while (true) {
            char c = get();
            if (c == '"') break;
            if (c == '\\') {
                char e = get();
                switch (e) {
                case '"': out.push_back('"'); break;
                case '\\': out.push_back('\\'); break;
                case '/': out.push_back('/'); break;
                case 'b': out.push_back('\b'); break;
                case 'f': out.push_back('\f'); break;
                case 'n': out.push_back('\n'); break;
                case 'r': out.push_back('\r'); break;
                case 't': out.push_back('\t'); break;
                default: throw std::runtime_error("JSON unsupported escape");
                }
            } else {
                out.push_back(c);
            }
        }
        return out;
    }

    JsonValue parse_number() {
        const size_t start = pos_;
        bool neg = false;
        if (s_[pos_] == '-') {
            neg = true;
            ++pos_;
        }
        bool is_float = false;
        while (pos_ < s_.size()) {
            char c = s_[pos_];
            if (std::isdigit(static_cast<unsigned char>(c))) {
                ++pos_;
            } else if (c == '.' || c == 'e' || c == 'E' || c == '+' || c == '-') {
                if ((c == '+' || c == '-') && pos_ > start && s_[pos_ - 1] != 'e' && s_[pos_ - 1] != 'E') break;
                is_float = true;
                ++pos_;
            } else {
                break;
            }
        }
        const std::string tok = s_.substr(start, pos_ - start);
        if (is_float) return JsonValue{std::stod(tok)};
        if (neg) return JsonValue{static_cast<int64_t>(std::stoll(tok))};
        return JsonValue{static_cast<uint64_t>(std::stoull(tok))};
    }
};

inline JsonValue parse_json(const std::string& text) {
    return JsonParser(text).parse();
}

// -----------------------------------------------------------------------------
// Canonical types for strict (guest_va, size_bytes, access, format) matching
// -----------------------------------------------------------------------------
enum class ResourceKind {
    StorageBuffer,
    Flatbuf,
    SampledImage,
    StorageImage,
    Sampler,
};

enum class AccessMode {
    Read,
    Write,
    ReadWrite,
};

inline std::string to_lower_ascii(std::string s) {
    for (char& c : s) c = static_cast<char>(std::tolower(static_cast<unsigned char>(c)));
    return s;
}

inline ResourceKind parse_resource_kind(const std::string& raw) {
    const std::string s = to_lower_ascii(raw);
    if (s == "storage_buffer" || s == "buffer" || s == "ssbo" || s == "guest_buffer")
        return ResourceKind::StorageBuffer;
    if (s == "flatbuf" || s == "flat_buffer")
        return ResourceKind::Flatbuf;
    if (s == "sampled_image" || s == "texture" || s == "image_read")
        return ResourceKind::SampledImage;
    if (s == "storage_image" || s == "image_write" || s == "rw_image")
        return ResourceKind::StorageImage;
    if (s == "sampler")
        return ResourceKind::Sampler;
    throw std::runtime_error("f952 unsupported binding kind: " + raw);
}

inline AccessMode parse_access_mode(const std::string& raw) {
    const std::string s = to_lower_ascii(raw);
    if (s == "read" || s == "ro" || s == "readonly" || s == "read_only" || s == "sample" || s == "gather")
        return AccessMode::Read;
    if (s == "write" || s == "wo" || s == "writeonly" || s == "write_only")
        return AccessMode::Write;
    if (s == "read_write" || s == "rw" || s == "readwrite" || s == "storage")
        return AccessMode::ReadWrite;
    throw std::runtime_error("f952 unsupported access mode: " + raw);
}

inline const char* access_mode_name(AccessMode a) {
    switch (a) {
    case AccessMode::Read: return "read";
    case AccessMode::Write: return "write";
    case AccessMode::ReadWrite: return "read_write";
    }
    return "unknown";
}

inline std::string canonicalize_format(const std::string& raw) {
    const std::string s = to_lower_ascii(raw);
    if (s == "raw" || s == "unformatted" || s == "ssbo" || s == "bytes" || s == "u32_raw" || s == "buffer")
        return "RAW";
    if (s == "r8_uint" || s == "r8ui" || s == "r8uint" || s == "vk_format_r8_uint" || s == "dfmt1_nfmt4")
        return "R8_UINT";
    if (s == "rg8_uint" || s == "r8g8_uint" || s == "rg8ui" || s == "r8g8uint" || s == "rg8uint" || s == "vk_format_r8g8_uint" || s == "dfmt3_nfmt4")
        return "RG8_UINT";
    if (s == "r8_unorm" || s == "r8" || s == "vk_format_r8_unorm" || s == "dfmt1_nfmt0")
        return "R8_UNORM";
    if (s == "rg8_unorm" || s == "r8g8_unorm" || s == "rg8" || s == "vk_format_r8g8_unorm" || s == "dfmt3_nfmt0")
        return "RG8_UNORM";
    if (s == "rgba32_uint" || s == "r32g32b32a32_uint" || s == "rgba32ui" || s == "vk_format_r32g32b32a32_uint")
        return "RGBA32_UINT";
    if (s == "r32_uint" || s == "r32ui" || s == "vk_format_r32_uint" || s == "dfmt4_nfmt4")
        return "R32_UINT";
    if (s == "r32_sfloat" || s == "r32f" || s == "vk_format_r32_sfloat" || s == "dfmt4_nfmt7")
        return "R32_SFLOAT";
    if (s == "rgba8_unorm" || s == "r8g8b8a8_unorm" || s == "vk_format_r8g8b8a8_unorm" || s == "dfmt10_nfmt0")
        return "RGBA8_UNORM";
    if (s == "rgba8_uint" || s == "r8g8b8a8_uint" || s == "rgba8ui" || s == "vk_format_r8g8b8a8_uint" || s == "dfmt10_nfmt4")
        return "RGBA8_UINT";
    if (s == "sampler" || s == "none")
        return "SAMPLER";
    throw std::runtime_error("f952 unrecognized format string: " + raw);
}

inline std::string canonical_image_format_from_gcn(uint8_t data_format, uint8_t num_format) {
    if (data_format == 1 && num_format == 4) return "R8_UINT";
    if (data_format == 3 && num_format == 4) return "RG8_UINT";
    if (data_format == 1 && num_format == 0) return "R8_UNORM";
    if (data_format == 3 && num_format == 0) return "RG8_UNORM";
    if (data_format == 4 && num_format == 4) return "R32_UINT";
    if (data_format == 4 && num_format == 7) return "R32_SFLOAT";
    if (data_format == 10 && num_format == 0) return "RGBA8_UNORM";
    if (data_format == 10 && num_format == 4) return "RGBA8_UINT";
    return "DFMT" + std::to_string(unsigned(data_format)) + "_NFMT" + std::to_string(unsigned(num_format));
}

// -----------------------------------------------------------------------------
// SPIR-V inspector: verifies declared bindings, PushConstant block, and
// OpTypeImage (SampledType, Dim, Arrayed, MS, Sampled, ImageFormat) before binding.
// -----------------------------------------------------------------------------
enum class SpirvSampledType {
    Unknown,
    Uint32,
    Sint32,
    Float32,
};

struct SpirvImageDecl {
    uint32_t set = 0;
    uint32_t binding = 0;
    SpirvSampledType sampled_type = SpirvSampledType::Unknown;
    uint32_t dim = 0;          // 1 = 2D
    uint32_t depth = 0;
    uint32_t arrayed = 0;
    uint32_t ms = 0;
    uint32_t sampled = 0;      // 1 = SampledImage, 2 = StorageImage
    uint32_t image_format = 0; // spv::ImageFormat (0 = Unknown, 14 = Rgba32ui, 37 = Rg8ui, 39 = R8ui)
};

struct SpirvBindingDecl {
    uint32_t set = 0;
    uint32_t binding = 0;
    VkDescriptorType descriptor_type = VK_DESCRIPTOR_TYPE_MAX_ENUM;
    std::optional<SpirvImageDecl> image;
};

struct SpirvModuleInspection {
    std::map<uint32_t, SpirvBindingDecl> set0_bindings;
    bool has_push_constant = false;
    uint32_t push_constant_max_offset = 0;
};

inline const char* spv_sampled_type_name(SpirvSampledType t) {
    switch (t) {
    case SpirvSampledType::Uint32: return "u32";
    case SpirvSampledType::Sint32: return "i32";
    case SpirvSampledType::Float32: return "f32";
    default: return "unknown";
    }
}

// Official SPIR-V ImageFormat enum values (SPIRV-Headers unified1/spirv.hpp).
static constexpr uint32_t kSpvImageFormatUnknown = 0;
static constexpr uint32_t kSpvImageFormatRgba32f = 1;
static constexpr uint32_t kSpvImageFormatR32f = 3;
static constexpr uint32_t kSpvImageFormatRgba8 = 4;
static constexpr uint32_t kSpvImageFormatR16 = 14;
static constexpr uint32_t kSpvImageFormatRgba16Snorm = 16;
static constexpr uint32_t kSpvImageFormatRg16Snorm = 17;
static constexpr uint32_t kSpvImageFormatRgba32ui = 30;
static constexpr uint32_t kSpvImageFormatRgba16ui = 31;
static constexpr uint32_t kSpvImageFormatRgba8ui = 32;
static constexpr uint32_t kSpvImageFormatR32ui = 33;
static constexpr uint32_t kSpvImageFormatRg8ui = 37;
static constexpr uint32_t kSpvImageFormatR8ui = 39;

inline std::string spv_image_format_name(uint32_t fmt) {
    switch (fmt) {
    case kSpvImageFormatUnknown: return "Unknown";
    case kSpvImageFormatRgba32f: return "Rgba32f";
    case kSpvImageFormatR32f: return "R32f";
    case kSpvImageFormatRgba8: return "Rgba8";
    case kSpvImageFormatR16: return "R16";
    case kSpvImageFormatRgba16Snorm: return "Rgba16Snorm";
    case kSpvImageFormatRg16Snorm: return "Rg16Snorm";
    case kSpvImageFormatRgba32ui: return "Rgba32ui";
    case kSpvImageFormatRgba16ui: return "Rgba16ui";
    case kSpvImageFormatRgba8ui: return "Rgba8ui";
    case kSpvImageFormatR32ui: return "R32ui";
    case kSpvImageFormatRg8ui: return "Rg8ui";
    case kSpvImageFormatR8ui: return "R8ui";
    default: return "SpvFmt_" + std::to_string(fmt);
    }
}

inline SpirvModuleInspection inspect_spirv_module(const std::vector<uint32_t>& spv) {
    if (spv.size() < 5 || spv[0] != 0x07230203u) {
        throw std::runtime_error("f952 SPIR-V magic/header invalid");
    }
    std::map<uint32_t, uint32_t> binding_of;
    std::map<uint32_t, uint32_t> set_of;
    std::map<uint32_t, uint32_t> ptr_pointee;
    std::map<uint32_t, uint32_t> array_elem;
    std::map<uint32_t, SpirvSampledType> scalar_type;
    std::map<uint32_t, SpirvImageDecl> image_types;
    std::set<uint32_t> sampler_types;
    std::set<uint32_t> struct_types;
    std::map<uint32_t, uint32_t> max_member_offset;
    struct Var { uint32_t ptr_type, id, storage_class; };
    std::vector<Var> vars;

    for (size_t i = 5; i < spv.size();) {
        const uint32_t op = spv[i] & 0xFFFFu;
        const uint32_t n = spv[i] >> 16;
        if (n == 0 || i + n > spv.size()) {
            throw std::runtime_error("f952 SPIR-V truncated instruction");
        }
        if (op == 71 && n >= 4) { // OpDecorate
            if (spv[i + 2] == 33) binding_of[spv[i + 1]] = spv[i + 3]; // Binding
            if (spv[i + 2] == 34) set_of[spv[i + 1]] = spv[i + 3];     // DescriptorSet
        } else if (op == 72 && n >= 5 && spv[i + 3] == 35) { // OpMemberDecorate Offset
            auto& cur = max_member_offset[spv[i + 1]];
            cur = std::max(cur, spv[i + 4]);
        } else if (op == 21 && n >= 4) { // OpTypeInt
            if (spv[i + 2] == 32) {
                scalar_type[spv[i + 1]] = spv[i + 3] == 0 ? SpirvSampledType::Uint32 : SpirvSampledType::Sint32;
            }
        } else if (op == 22 && n >= 3) { // OpTypeFloat
            if (spv[i + 2] == 32) scalar_type[spv[i + 1]] = SpirvSampledType::Float32;
        } else if (op == 25 && n >= 9) { // OpTypeImage
            SpirvImageDecl decl{};
            auto st = scalar_type.find(spv[i + 2]);
            decl.sampled_type = st == scalar_type.end() ? SpirvSampledType::Unknown : st->second;
            decl.dim = spv[i + 3];
            decl.depth = spv[i + 4];
            decl.arrayed = spv[i + 5];
            decl.ms = spv[i + 6];
            decl.sampled = spv[i + 7];
            decl.image_format = spv[i + 8];
            image_types[spv[i + 1]] = decl;
        } else if (op == 26 && n >= 2) { // OpTypeSampler
            sampler_types.insert(spv[i + 1]);
        } else if ((op == 28 || op == 29) && n >= 3) { // OpTypeArray / OpTypeRuntimeArray
            array_elem[spv[i + 1]] = spv[i + 2];
        } else if (op == 30 && n >= 2) { // OpTypeStruct
            struct_types.insert(spv[i + 1]);
        } else if (op == 32 && n >= 4) { // OpTypePointer
            ptr_pointee[spv[i + 1]] = spv[i + 3];
        } else if (op == 59 && n >= 4) { // OpVariable
            vars.push_back({spv[i + 1], spv[i + 2], spv[i + 3]});
        }
        i += n;
    }

    SpirvModuleInspection out;
    for (const Var& v : vars) {
        if (v.storage_class == 9) { // PushConstant
            out.has_push_constant = true;
            auto pt = ptr_pointee.find(v.ptr_type);
            if (pt != ptr_pointee.end()) {
                auto mo = max_member_offset.find(pt->second);
                if (mo != max_member_offset.end()) out.push_constant_max_offset = mo->second;
            }
            continue;
        }
        auto bit = binding_of.find(v.id);
        if (bit == binding_of.end()) continue;
        const uint32_t set = set_of.count(v.id) ? set_of[v.id] : 0u;
        if (set != 0u) {
            throw std::runtime_error("f952 SPIR-V uses unsupported descriptor set " + std::to_string(set));
        }
        SpirvBindingDecl bd{};
        bd.set = set;
        bd.binding = bit->second;
        if (v.storage_class == 12 || v.storage_class == 2) { // StorageBuffer / Uniform
            bd.descriptor_type = VK_DESCRIPTOR_TYPE_STORAGE_BUFFER;
        } else if (v.storage_class == 0) { // UniformConstant
            uint32_t t = ptr_pointee.count(v.ptr_type) ? ptr_pointee[v.ptr_type] : 0u;
            if (array_elem.count(t)) t = array_elem[t];
            if (image_types.count(t)) {
                SpirvImageDecl img = image_types[t];
                img.set = set;
                img.binding = bd.binding;
                bd.descriptor_type = img.sampled == 2 ? VK_DESCRIPTOR_TYPE_STORAGE_IMAGE
                                                      : VK_DESCRIPTOR_TYPE_SAMPLED_IMAGE;
                bd.image = img;
            } else if (sampler_types.count(t)) {
                bd.descriptor_type = VK_DESCRIPTOR_TYPE_SAMPLER;
            } else {
                throw std::runtime_error("f952 SPIR-V UniformConstant binding has unsupported type at binding " +
                                         std::to_string(bd.binding));
            }
        } else {
            continue;
        }
        out.set0_bindings[bd.binding] = bd;
    }
    return out;
}

enum class ImageViewStrategy {
    WidenedRgba32Uint,
    NativeFormat,
};

struct ImageViewDecision {
    ImageViewStrategy strategy = ImageViewStrategy::WidenedRgba32Uint;
    VkFormat vk_format = VK_FORMAT_R32G32B32A32_UINT;
    std::string justification;
};

// Verifies SPIR-V OpTypeImage against the bank's image format and decides whether
// a native view (R8_UINT/R8G8_UINT) or widened RGBA32_UINT view is required.
inline ImageViewDecision verify_spirv_image_view(const SpirvImageDecl& spv_img,
                                                 ResourceKind expected_kind,
                                                 const std::string& bank_format,
                                                 bool prefer_native = false) {
    if (spv_img.dim != 1 || spv_img.depth != 0 || spv_img.arrayed != 0 || spv_img.ms != 0) {
        throw std::runtime_error("f952 SPIR-V image at binding " + std::to_string(spv_img.binding) +
                                 " is not single-sample non-arrayed 2D (dim=" + std::to_string(spv_img.dim) + ")");
    }
    const bool spv_is_storage = (spv_img.sampled == 2);
    const bool want_storage = (expected_kind == ResourceKind::StorageImage);
    if (spv_is_storage != want_storage) {
        throw std::runtime_error("f952 SPIR-V image sampled/storage mismatch at binding " +
                                 std::to_string(spv_img.binding));
    }
    const bool bank_is_uint = (bank_format == "R8_UINT" || bank_format == "RG8_UINT" ||
                               bank_format == "RGBA32_UINT" || bank_format == "R32_UINT" ||
                               bank_format == "RGBA8_UINT");
    if (!bank_is_uint) {
        throw std::runtime_error("f952 unsupported non-UINT bank image format: " + bank_format);
    }
    if (spv_img.sampled_type != SpirvSampledType::Uint32) {
        throw std::runtime_error("f952 SPIR-V SampledType mismatch at binding " +
                                 std::to_string(spv_img.binding) + ": shader declares " +
                                 spv_sampled_type_name(spv_img.sampled_type) +
                                 " but bank image is " + bank_format + " (VUID-vkCmdDispatch-format-07753)");
    }

    VkFormat native_vk = VK_FORMAT_UNDEFINED;
    if (bank_format == "R8_UINT") native_vk = VK_FORMAT_R8_UINT;
    else if (bank_format == "RG8_UINT") native_vk = VK_FORMAT_R8G8_UINT;
    else if (bank_format == "R32_UINT") native_vk = VK_FORMAT_R32_UINT;
    else if (bank_format == "RGBA8_UINT") native_vk = VK_FORMAT_R8G8B8A8_UINT;
    else if (bank_format == "RGBA32_UINT") native_vk = VK_FORMAT_R32G32B32A32_UINT;

    // Explicit SPIR-V ImageFormat must match strictly (official unified1/spirv.hpp values).
    if (spv_img.image_format == kSpvImageFormatRgba32ui) { // 30
        return {ImageViewStrategy::WidenedRgba32Uint, VK_FORMAT_R32G32B32A32_UINT,
                "SPIR-V declares explicit ImageFormat=Rgba32ui (30) with SampledType=u32; requires widened RGBA32_UINT view"};
    }
    if (spv_img.image_format == kSpvImageFormatR8ui) { // 39
        if (bank_format != "R8_UINT") {
            throw std::runtime_error("f952 SPIR-V declares R8ui (39) but bank image is " + bank_format);
        }
        return {ImageViewStrategy::NativeFormat, VK_FORMAT_R8_UINT,
                "SPIR-V declares explicit ImageFormat=R8ui (39); requires native R8_UINT view"};
    }
    if (spv_img.image_format == kSpvImageFormatRg8ui) { // 37
        if (bank_format != "RG8_UINT") {
            throw std::runtime_error("f952 SPIR-V declares Rg8ui (37) but bank image is " + bank_format);
        }
        return {ImageViewStrategy::NativeFormat, VK_FORMAT_R8G8_UINT,
                "SPIR-V declares explicit ImageFormat=Rg8ui (37); requires native R8G8_UINT view"};
    }
    if (spv_img.image_format != kSpvImageFormatUnknown) { // Any other non-Unknown explicit format is incompatible
        throw std::runtime_error("f952 SPIR-V declares incompatible explicit ImageFormat=" +
                                 spv_image_format_name(spv_img.image_format) + " (" +
                                 std::to_string(spv_img.image_format) + ") for bank image " + bank_format);
    }

    // ImageFormat == Unknown (0), SampledType == Uint32 (standard for f952 non-atomic UINT images).
    if (prefer_native && native_vk != VK_FORMAT_UNDEFINED && native_vk != VK_FORMAT_R32G32B32A32_UINT) {
        return {ImageViewStrategy::NativeFormat, native_vk,
                "SPIR-V declares ImageFormat=Unknown + SampledType=u32; native view explicitly requested"};
    }
    return {ImageViewStrategy::WidenedRgba32Uint, VK_FORMAT_R32G32B32A32_UINT,
            "SPIR-V declares ImageFormat=Unknown + SampledType=u32 (no explicit format qualifier); "
            "widened RGBA32_UINT view matches bank UINT4 storage/sampled layout and VUID-07753"};
}

// -----------------------------------------------------------------------------
// Metadata & Bank Resource Catalog for strict non-ordinal matching
// -----------------------------------------------------------------------------
struct F952BindingSpec {
    uint32_t spirv_binding = 0;
    ResourceKind kind = ResourceKind::StorageBuffer;
    uint64_t guest_va = 0;
    uint64_t size_bytes = 0;
    AccessMode access = AccessMode::Read;
    std::string format; // canonicalized
    std::optional<uint32_t> buffer_slot; // index into PushData::buf_offsets (0..39)
    std::optional<uint32_t> expected_alignment_offset;
    bool prefer_native_view = false;
    std::optional<uint32_t> width;
    std::optional<uint32_t> height;
    std::optional<uint32_t> pitch;
};

struct F952Metadata {
    uint32_t push_data_size = sizeof(PushData);
    uint32_t ud_mask = 0;
    std::optional<uint64_t> code_addr;
    std::optional<std::array<uint32_t, 3>> workgroup_size;
    std::optional<uint32_t> subgroup_size;
    std::optional<std::array<uint32_t, kNumUserDataRegs>> expected_user_data;
    std::optional<std::string> expected_payload_hex;
    std::vector<F952BindingSpec> bindings;
};

inline F952Metadata parse_f952_metadata(const std::string& json_text) {
    const JsonValue root = parse_json(json_text);
    if (!root.is_object()) throw std::runtime_error("f952 metadata root must be JSON object");

    F952Metadata meta;

    // 1. push_data section (required, resource.h:132 layout)
    const JsonValue* pd = root.find("push_data");
    if (!pd || !pd->is_object()) {
        throw std::runtime_error("f952 metadata missing required 'push_data' object");
    }
    if (const JsonValue* sz = pd->find("size_bytes") ? pd->find("size_bytes") : pd->find("size")) {
        meta.push_data_size = sz->as_u32("push_data.size_bytes");
        if (meta.push_data_size == 0 || meta.push_data_size > 128u || meta.push_data_size > sizeof(PushData)) {
            throw std::runtime_error("f952 push_data.size_bytes out of native PushData(120B) range: " +
                                     std::to_string(meta.push_data_size));
        }
    }
    if (const JsonValue* off = pd->find("ud_regs_offset")) {
        if (off->as_u32("push_data.ud_regs_offset") != offsetof(PushData, ud_regs)) {
            throw std::runtime_error("f952 push_data.ud_regs_offset != 16 (resource.h:132)");
        }
    }
    if (const JsonValue* off = pd->find("buf_offsets_offset")) {
        if (off->as_u32("push_data.buf_offsets_offset") != offsetof(PushData, buf_offsets)) {
            throw std::runtime_error("f952 push_data.buf_offsets_offset != 80 (resource.h:132)");
        }
    }
    if (const JsonValue* lay = pd->find("layout")) {
        const auto& lobj = lay->as_object("push_data.layout");
        auto check_off = [&](const char* k, size_t expect) {
            auto it = lobj.find(k);
            if (it == lobj.end()) return;
            uint32_t v = it->second.is_object() ? it->second.find("offset")->as_u32(k) : it->second.as_u32(k);
            if (v != expect) throw std::runtime_error(std::string("f952 push_data.layout.") + k + " offset mismatch");
        };
        check_off("xoffset", offsetof(PushData, xoffset));
        check_off("yoffset", offsetof(PushData, yoffset));
        check_off("xscale", offsetof(PushData, xscale));
        check_off("yscale", offsetof(PushData, yscale));
        check_off("ud_regs", offsetof(PushData, ud_regs));
        check_off("buf_offsets", offsetof(PushData, buf_offsets));
    }
    if (const JsonValue* ph = pd->find("payload_hex")) {
        meta.expected_payload_hex = ph->as_string("push_data.payload_hex");
    }

    // 2. runtime_info section (required)
    const JsonValue* ri = root.find("runtime_info");
    if (!ri || !ri->is_object()) {
        throw std::runtime_error("f952 metadata missing required 'runtime_info' object");
    }
    if (const JsonValue* ca = ri->find("code_addr") ? ri->find("code_addr") : ri->find("code_address")) {
        meta.code_addr = ca->as_u64("runtime_info.code_addr");
    }
    if (const JsonValue* sg = ri->find("subgroup_size")) {
        meta.subgroup_size = sg->as_u32("runtime_info.subgroup_size");
    } else if (const JsonValue* prof = root.find("profile")) {
        if (const JsonValue* psg = prof->find("subgroup_size")) {
            meta.subgroup_size = psg->as_u32("profile.subgroup_size");
        }
    }
    if (const JsonValue* wg = ri->find("workgroup_size") ? ri->find("workgroup_size") : ri->find("workgroup")) {
        const auto& arr = wg->as_array("runtime_info.workgroup_size");
        if (arr.size() != 3) throw std::runtime_error("f952 runtime_info.workgroup_size must have 3 elements");
        meta.workgroup_size = std::array<uint32_t, 3>{
            arr[0].as_u32("wg[0]"), arr[1].as_u32("wg[1]"), arr[2].as_u32("wg[2]")};
    }
    if (const JsonValue* ud = ri->find("user_data")) {
        const auto& arr = ud->as_array("runtime_info.user_data");
        if (arr.size() != kNumUserDataRegs) {
            throw std::runtime_error("f952 runtime_info.user_data must have 16 dwords");
        }
        std::array<uint32_t, kNumUserDataRegs> u{};
        for (size_t i = 0; i < kNumUserDataRegs; ++i) u[i] = arr[i].as_u32("user_data[i]");
        meta.expected_user_data = u;
    }

    // ud_mask / user_data_mask can be in push_data or runtime_info (must be present in at least one)
    const JsonValue* udm = pd->find("ud_mask") ? pd->find("ud_mask")
                         : (ri->find("ud_mask") ? ri->find("ud_mask") : ri->find("user_data_mask"));
    if (!udm) {
        throw std::runtime_error("f952 metadata missing required 'ud_mask' in push_data/runtime_info");
    }
    meta.ud_mask = udm->as_u32("ud_mask");
    if (meta.ud_mask > 0xFFFFu) {
        throw std::runtime_error("f952 ud_mask exceeds 16 user_data registers");
    }

    // 3. bindings array (required)
    const JsonValue* bnds = root.find("bindings");
    if (!bnds || !bnds->is_array()) {
        throw std::runtime_error("f952 metadata missing required 'bindings' array");
    }
    std::set<uint32_t> seen_bindings;
    std::set<uint32_t> seen_buffer_slots;
    for (const JsonValue& item : bnds->as_array("bindings")) {
        if (!item.is_object()) throw std::runtime_error("f952 binding entry must be object");
        F952BindingSpec spec{};
        const JsonValue* jb = item.find("spirv_binding") ? item.find("spirv_binding") : item.find("binding");
        if (!jb) throw std::runtime_error("f952 binding missing 'spirv_binding'");
        spec.spirv_binding = jb->as_u32("binding.spirv_binding");
        if (!seen_bindings.insert(spec.spirv_binding).second) {
            throw std::runtime_error("f952 duplicate spirv_binding: " + std::to_string(spec.spirv_binding));
        }
        const JsonValue* jk = item.find("kind") ? item.find("kind")
                            : (item.find("descriptor_type") ? item.find("descriptor_type") : item.find("type"));
        if (!jk) throw std::runtime_error("f952 binding missing 'kind'");
        spec.kind = parse_resource_kind(jk->as_string("binding.kind"));
        if (spec.kind == ResourceKind::StorageBuffer) {
            if (const JsonValue* jbt = item.find("buffer_type")) {
                const uint32_t bt = jbt->as_u32("binding.buffer_type");
                if (bt == 1u) spec.kind = ResourceKind::Flatbuf;
                else if (bt != 0u) throw std::runtime_error("f952 unsupported buffer_type: " + std::to_string(bt));
            }
        }

        const JsonValue* ja = item.find("access");
        if (!ja) throw std::runtime_error("f952 binding missing 'access'");
        spec.access = parse_access_mode(ja->as_string("binding.access"));

        if (const JsonValue* jf = item.find("format")) {
            spec.format = canonicalize_format(jf->as_string("binding.format"));
        } else if (spec.kind == ResourceKind::StorageBuffer || spec.kind == ResourceKind::Flatbuf) {
            if (item.find("buffer_type") == nullptr) {
                throw std::runtime_error("f952 binding missing 'format'");
            }
            spec.format = "RAW";
        } else if (spec.kind == ResourceKind::SampledImage || spec.kind == ResourceKind::StorageImage) {
            const JsonValue* jdf = item.find("guest_data_format");
            const JsonValue* jnf = item.find("guest_number_format");
            if (jdf && jnf) {
                spec.format = canonical_image_format_from_gcn(
                    static_cast<uint8_t>(jdf->as_u32("guest_data_format")),
                    static_cast<uint8_t>(jnf->as_u32("guest_number_format")));
                if (const JsonValue* jvkf = item.find("vk_format")) {
                    if (const JsonValue* jnm = jvkf->find("name")) {
                        const std::string vk_canon = canonicalize_format(jnm->as_string("vk_format.name"));
                        if (vk_canon != spec.format) {
                            throw std::runtime_error("f952 image guest format disagrees with vk_format.name");
                        }
                    }
                }
            } else {
                throw std::runtime_error("f952 image binding missing 'format' and guest_data_format/guest_number_format");
            }
        } else if (spec.kind == ResourceKind::Sampler) {
            spec.format = "SAMPLER";
        }

        const JsonValue* jva = item.find("guest_va");
        const JsonValue* jsz = item.find("size_bytes");
        if (spec.kind != ResourceKind::Sampler && spec.kind != ResourceKind::Flatbuf) {
            if (!jva || jva->is_null() || !jsz || jsz->is_null()) {
                throw std::runtime_error("f952 non-sampler binding missing 'guest_va' or 'size_bytes'");
            }
            spec.guest_va = jva->as_u64("binding.guest_va");
            spec.size_bytes = jsz->as_u64("binding.size_bytes");
            if (spec.guest_va == 0 || spec.size_bytes == 0) {
                throw std::runtime_error("f952 binding has zero guest_va or size_bytes");
            }
        } else {
            spec.guest_va = (jva && !jva->is_null()) ? jva->as_u64("binding.guest_va") : 0;
            spec.size_bytes = (jsz && !jsz->is_null()) ? jsz->as_u64("binding.size_bytes") : 0;
        }

        if (spec.kind == ResourceKind::StorageBuffer || spec.kind == ResourceKind::Flatbuf) {
            const JsonValue* js = item.find("buffer_slot") ? item.find("buffer_slot") : item.find("buf_offset_slot");
            const JsonValue* jao = item.find("alignment_offset_bytes");
            uint32_t slot = 0;
            if (js) {
                slot = js->as_u32("binding.buffer_slot");
            } else if (jao && item.find("buffer_type")) {
                // E2 f952 exporter encodes buffer_slot via explicit Vulkan binding index + alignment_offset_bytes.
                slot = spec.spirv_binding;
                spec.expected_alignment_offset = jao->as_u32("binding.alignment_offset_bytes");
            } else {
                throw std::runtime_error("f952 buffer binding " + std::to_string(spec.spirv_binding) +
                                         " missing required explicit 'buffer_slot'");
            }
            if (slot >= kNumBuffers) {
                throw std::runtime_error("f952 buffer_slot >= 40");
            }
            if (!seen_buffer_slots.insert(slot).second) {
                throw std::runtime_error("f952 duplicate buffer_slot: " + std::to_string(slot));
            }
            spec.buffer_slot = slot;
        }
        if (const JsonValue* jn = item.find("prefer_native_view")) {
            spec.prefer_native_view = jn->as_bool("binding.prefer_native_view");
        }
        if (const JsonValue* jw = item.find("width")) spec.width = jw->as_u32("binding.width");
        if (const JsonValue* jh = item.find("height")) spec.height = jh->as_u32("binding.height");
        if (const JsonValue* jdims = item.find("dimensions")) {
            const auto& darr = jdims->as_array("binding.dimensions");
            if (darr.size() >= 2) {
                spec.width = darr[0].as_u32("dimensions[0]");
                spec.height = darr[1].as_u32("dimensions[1]");
            }
        }
        if (const JsonValue* jp = item.find("pitch")) spec.pitch = jp->as_u32("binding.pitch");

        // Sanity: sampled_image must be Read; storage_image must be Write or ReadWrite
        if (spec.kind == ResourceKind::SampledImage && spec.access != AccessMode::Read) {
            throw std::runtime_error("f952 sampled_image must have access=read");
        }
        if (spec.kind == ResourceKind::StorageImage && spec.access == AccessMode::Read) {
            throw std::runtime_error("f952 storage_image cannot have access=read");
        }

        meta.bindings.push_back(std::move(spec));
    }
    return meta;
}

// -----------------------------------------------------------------------------
// Bank resource catalog + strict (guest_va, size_bytes, access, format) matcher
// -----------------------------------------------------------------------------
struct BankBufferEntry {
    uint64_t guest_va = 0;
    uint64_t size_bytes = 0;
    AccessMode access = AccessMode::Read;
    std::string format = "RAW";
    // Physical backing identity (used to detect true ambiguity vs duplicate alias)
    uint64_t union_base = 0;
    uint64_t descriptor_offset = 0;
    uint32_t residual = 0;
    VkBuffer vk_buffer = VK_NULL_HANDLE;
};

struct BankImageEntry {
    uint64_t guest_va = 0;
    uint64_t size_bytes = 0; // captured/logical size in bytes (pitch * padded_h * bpp or width*height*bpp)
    uint64_t logical_bytes = 0; // width * height * bpp
    AccessMode access = AccessMode::Read;
    std::string format; // e.g. "R8_UINT", "RG8_UINT"
    uint32_t width = 0;
    uint32_t height = 0;
    uint32_t pitch = 0;
    uint8_t data_format = 0;
    uint8_t num_format = 0;
    uint8_t tiling_index = 0;
    VkImage vk_image = VK_NULL_HANDLE;
    VkImageView vk_view = VK_NULL_HANDLE;
    VkFormat vk_format = VK_FORMAT_UNDEFINED;
};

struct BankSamplerEntry {
    AccessMode access = AccessMode::Read;
    std::string format = "SAMPLER";
    VkSampler vk_sampler = VK_NULL_HANDLE;
};

struct BankResourceCatalog {
    std::vector<BankBufferEntry> buffers;
    std::vector<BankImageEntry> images;
    std::vector<BankSamplerEntry> samplers;
    std::vector<uint32_t> flatbuf_words;
};

struct MatchedBinding {
    F952BindingSpec spec;
    std::optional<BankBufferEntry> buffer;
    std::optional<BankImageEntry> image;
    std::optional<BankSamplerEntry> sampler;
    std::optional<ImageViewDecision> image_decision;
    bool is_flatbuf = false;
};

inline bool access_compatible(AccessMode req, AccessMode bank, ResourceKind kind) {
    if (req == bank) return true;
    // Storage targets in the bank are marked ReadWrite; a write-only shader binding may bind to it.
    if ((kind == ResourceKind::StorageImage || kind == ResourceKind::StorageBuffer) &&
        req == AccessMode::Write && bank == AccessMode::ReadWrite) {
        return true;
    }
    return false;
}

inline PushData build_f952_push_data(const std::array<uint32_t, kNumUserDataRegs>& user_data,
                                     uint32_t ud_mask,
                                     const std::vector<std::pair<uint32_t, uint32_t>>& buf_slot_residuals,
                                     float xoffset = 0.0f, float yoffset = 0.0f,
                                     float xscale = 1.0f, float yscale = 1.0f) {
    if (ud_mask > 0xFFFFu) {
        throw std::runtime_error("f952 build_f952_push_data: ud_mask > 0xFFFF");
    }
    PushData push{};
    push.xoffset = xoffset;
    push.yoffset = yoffset;
    push.xscale = xscale;
    push.yscale = yscale;

    // Exact shadPS4 f952 Shader::Info::PushUd semantics (info.h:175):
    // packs user_data[bit] densely in ascending bit order of ud_mask.
    uint32_t out_idx = 0;
    uint32_t mask = ud_mask;
    while (mask != 0) {
        uint32_t bit = 0;
        while (((mask >> bit) & 1u) == 0) ++bit;
        mask &= ~(1u << bit);
        push.ud_regs[out_idx++] = user_data[bit];
    }

    std::set<uint32_t> seen_slots;
    for (const auto& [slot, residual] : buf_slot_residuals) {
        if (!seen_slots.insert(slot).second) {
            throw std::runtime_error("f952 build_f952_push_data: duplicate buffer_slot " + std::to_string(slot));
        }
        push.AddOffset(slot, residual);
    }
    return push;
}

inline std::vector<MatchedBinding> match_f952_bindings(const F952Metadata& meta,
                                                       const SpirvModuleInspection& spv_info,
                                                       const BankResourceCatalog& catalog) {
    std::vector<MatchedBinding> out;
    out.reserve(meta.bindings.size());

    // Every binding declared in SPIR-V set 0 must be covered by metadata (no silent unbound descriptors).
    std::set<uint32_t> meta_binding_ids;
    for (const auto& b : meta.bindings) meta_binding_ids.insert(b.spirv_binding);
    for (const auto& [spv_b, decl] : spv_info.set0_bindings) {
        if (!meta_binding_ids.count(spv_b)) {
            throw std::runtime_error("f952 SPIR-V declares binding " + std::to_string(spv_b) +
                                     " not present in metadata");
        }
    }

    for (const F952BindingSpec& spec : meta.bindings) {
        auto spv_it = spv_info.set0_bindings.find(spec.spirv_binding);
        if (spv_it == spv_info.set0_bindings.end()) {
            throw std::runtime_error("f952 metadata binding " + std::to_string(spec.spirv_binding) +
                                     " not declared in SPIR-V");
        }
        const SpirvBindingDecl& spv_decl = spv_it->second;

        MatchedBinding mb{};
        mb.spec = spec;

        if (spec.kind == ResourceKind::Flatbuf) {
            if (spv_decl.descriptor_type != VK_DESCRIPTOR_TYPE_STORAGE_BUFFER) {
                throw std::runtime_error("f952 flatbuf binding does not match SPIR-V StorageBuffer");
            }
            if (catalog.flatbuf_words.empty()) {
                throw std::runtime_error("f952 flatbuf requested but bank has no flatbuf");
            }
            mb.is_flatbuf = true;
            out.push_back(std::move(mb));
            continue;
        }

        if (spec.kind == ResourceKind::StorageBuffer) {
            if (spv_decl.descriptor_type != VK_DESCRIPTOR_TYPE_STORAGE_BUFFER) {
                throw std::runtime_error("f952 buffer binding " + std::to_string(spec.spirv_binding) +
                                         " descriptor type mismatch with SPIR-V");
            }
            std::vector<BankBufferEntry> hits;
            for (const auto& cand : catalog.buffers) {
                if (cand.guest_va == spec.guest_va &&
                    cand.size_bytes == spec.size_bytes &&
                    cand.format == spec.format &&
                    access_compatible(spec.access, cand.access, spec.kind)) {
                    // Deduplicate identical physical backing
                    bool dup = false;
                    for (const auto& h : hits) {
                        if (h.union_base == cand.union_base &&
                            h.descriptor_offset == cand.descriptor_offset &&
                            h.residual == cand.residual &&
                            h.vk_buffer == cand.vk_buffer) {
                            dup = true;
                            break;
                        }
                    }
                    if (!dup) hits.push_back(cand);
                }
            }
            if (hits.empty()) {
                std::ostringstream os;
                os << "f952 missing buffer binding " << spec.spirv_binding
                   << " for (guest_va=0x" << std::hex << spec.guest_va << std::dec
                   << ", size_bytes=" << spec.size_bytes
                   << ", access=" << access_mode_name(spec.access)
                   << ", format=" << spec.format << ")";
                throw std::runtime_error(os.str());
            }
            if (hits.size() > 1) {
                std::ostringstream os;
                os << "f952 ambiguous buffer binding " << spec.spirv_binding
                   << " (" << hits.size() << " distinct candidates) for guest_va=0x"
                   << std::hex << spec.guest_va << std::dec;
                throw std::runtime_error(os.str());
            }
            if (spec.expected_alignment_offset && hits.front().residual != *spec.expected_alignment_offset) {
                throw std::runtime_error("f952 buffer binding " + std::to_string(spec.spirv_binding) +
                                         " residual mismatch: bank=" + std::to_string(hits.front().residual) +
                                         " metadata=" + std::to_string(*spec.expected_alignment_offset));
            }
            mb.buffer = hits.front();
            out.push_back(std::move(mb));
            continue;
        }

        if (spec.kind == ResourceKind::SampledImage || spec.kind == ResourceKind::StorageImage) {
            const VkDescriptorType want_dt = (spec.kind == ResourceKind::StorageImage)
                                                 ? VK_DESCRIPTOR_TYPE_STORAGE_IMAGE
                                                 : VK_DESCRIPTOR_TYPE_SAMPLED_IMAGE;
            if (spv_decl.descriptor_type != want_dt || !spv_decl.image.has_value()) {
                throw std::runtime_error("f952 image binding " + std::to_string(spec.spirv_binding) +
                                         " descriptor type mismatch with SPIR-V");
            }
            std::vector<BankImageEntry> hits;
            for (const auto& cand : catalog.images) {
                const bool size_ok = (cand.size_bytes == spec.size_bytes) ||
                                     (cand.logical_bytes != 0 && cand.logical_bytes == spec.size_bytes);
                if (cand.guest_va == spec.guest_va &&
                    size_ok &&
                    cand.format == spec.format &&
                    access_compatible(spec.access, cand.access, spec.kind)) {
                    bool dup = false;
                    for (const auto& h : hits) {
                        if (h.vk_image == cand.vk_image && h.vk_view == cand.vk_view &&
                            h.width == cand.width && h.height == cand.height && h.pitch == cand.pitch) {
                            dup = true;
                            break;
                        }
                    }
                    if (!dup) hits.push_back(cand);
                }
            }
            if (hits.empty()) {
                std::ostringstream os;
                os << "f952 missing image binding " << spec.spirv_binding
                   << " for (guest_va=0x" << std::hex << spec.guest_va << std::dec
                   << ", size_bytes=" << spec.size_bytes
                   << ", access=" << access_mode_name(spec.access)
                   << ", format=" << spec.format << ")";
                throw std::runtime_error(os.str());
            }
            if (hits.size() > 1) {
                std::ostringstream os;
                os << "f952 ambiguous image binding " << spec.spirv_binding
                   << " (" << hits.size() << " distinct candidates) for guest_va=0x"
                   << std::hex << spec.guest_va << std::dec;
                throw std::runtime_error(os.str());
            }
            const BankImageEntry& matched = hits.front();
            if (spec.width && *spec.width != matched.width) {
                throw std::runtime_error("f952 image width mismatch at binding " + std::to_string(spec.spirv_binding));
            }
            if (spec.height && *spec.height != matched.height) {
                throw std::runtime_error("f952 image height mismatch at binding " + std::to_string(spec.spirv_binding));
            }
            if (spec.pitch && *spec.pitch != matched.pitch) {
                throw std::runtime_error("f952 image pitch mismatch at binding " + std::to_string(spec.spirv_binding));
            }
            // Verify SPIR-V OpTypeImage BEFORE binding view
            mb.image_decision = verify_spirv_image_view(*spv_decl.image, spec.kind, matched.format,
                                                        spec.prefer_native_view);
            mb.image = matched;
            out.push_back(std::move(mb));
            continue;
        }

        if (spec.kind == ResourceKind::Sampler) {
            if (spv_decl.descriptor_type != VK_DESCRIPTOR_TYPE_SAMPLER) {
                throw std::runtime_error("f952 sampler binding " + std::to_string(spec.spirv_binding) +
                                         " descriptor type mismatch with SPIR-V");
            }
            if (catalog.samplers.size() != 1) {
                throw std::runtime_error("f952 sampler binding missing or ambiguous (bank samplers=" +
                                         std::to_string(catalog.samplers.size()) + ")");
            }
            mb.sampler = catalog.samplers.front();
            out.push_back(std::move(mb));
            continue;
        }
    }
    return out;
}

} // namespace f952
