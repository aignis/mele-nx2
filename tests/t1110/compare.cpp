#include <fstream>
#include <iostream>
#include "common/serdes.h"
#include "shader_recompiler/info.h"
#include "shader_recompiler/specialization.h"
#include "video_core/renderer_vulkan/vk_graphics_pipeline.h"
#include "video_core/renderer_vulkan/vk_compute_pipeline.h"
#include "native_serializers.inc"

#include <boost/container/small_vector.hpp>
#include "layouts.inc"

using Bytes = std::vector<u8>;

static void check(bool result, const char* message) {
    if (!result) throw std::runtime_error(message);
}

static Bytes read_file(const char* path) {
    std::ifstream stream(path, std::ios::binary);
    check(stream.good(), "open input");
    return {std::istreambuf_iterator<char>(stream), {}};
}

struct Meta {
    Shader::Info info{};
    Shader::StageSpecialization spec{};
    Bytes active;
    explicit Meta(Bytes data) : active(data) {
        Serialization::Archive ar{std::move(data)};
        const auto begin = ar.CurrPtr();
        Serialization::Reader reader{ar};
        u32 version, binary;
        u64 hash, index;
        reader.Read(version); reader.Read(binary); reader.Read(hash); reader.Read(index);
        check(version == 478 && binary == 478, "version");
        spec.info = &info;
        check(spec.Deserialize(ar), "spec deserialize");
        const auto offset = ar.CurrPtr() - begin;
        check(info.Deserialize(ar), "info deserialize");
        check(info.flattened_ud_buf.size() >= 16, "missing user data");
        info.user_data = std::span(info.flattened_ud_buf).first(16);
        // Compare every serialized byte outside the inactive extent of these
        // four containers and the end padding. Each input supplies its own sizes.
        auto clear = [&](size_t first, size_t last) {
            check(first <= last && offset + last <= active.size(), "resource extent");
            std::fill(active.begin()+offset+first, active.begin()+offset+last, 0);
        };
        auto spare = [&](const auto& list) {
            size_t start = reinterpret_cast<const u8*>(list.data()) -
                           reinterpret_cast<const u8*>(&info);
            clear(start + list.size()*sizeof(list[0]), start + list.capacity()*sizeof(list[0]));
        };
        spare(info.buffers); spare(info.images); spare(info.samplers); spare(info.fmasks);
        // When an inline slot becomes live, assignment may leave its C++ tail
        // padding seeded. The last declared member is is_formatted in ABI 89.
        using Buffer = Shader::BufferResource;
        constexpr auto buffer_end = offsetof(Buffer, is_formatted) + sizeof(Buffer::is_formatted);
        static_assert(sizeof(Buffer) == 32 && buffer_end == 31);
        for (const auto& buffer : info.buffers) {
            auto pos = reinterpret_cast<const u8*>(&buffer) - reinterpret_cast<const u8*>(&info);
            clear(pos + buffer_end, pos + sizeof(Buffer));
        }
        clear(offsetof(Shader::InfoPersistent, uses_dma) + sizeof(info.uses_dma),
              sizeof(Shader::InfoPersistent));
    }
};

static void compare_meta(Meta& a, Meta& b) {
    check(a.spec.buffers.size() == b.spec.buffers.size() &&
          a.spec.images.size() == b.spec.images.size() &&
          a.spec.samplers.size() == b.spec.samplers.size(), "specialization sizes");
    check(a.spec == b.spec && b.spec == a.spec, "bidirectional specialization");
    check(a.spec.start == b.spec.start, "start bindings");
    auto ba = a.spec.start, bb = b.spec.start;
    a.info.AddBindings(ba); b.info.AddBindings(bb);
    check(ba == bb, "end bindings");
    ba = a.spec.start; bb = b.spec.start;
    Shader::PushData pa{}, pb{};
    a.info.PushUd(ba, pa); b.info.PushUd(bb, pb);
    check(ba == bb && pa.ud_regs == pb.ud_regs, "push user data");
    check(a.active == b.active, "active metadata");
}

template<class K, class S>
static void compare_key(Serialization::Archive& a, Serialization::Archive& b) {
    K ka{}, kb{};
    S sa{}, sb{};
    check(ka.Deserialize(a) && kb.Deserialize(b), "pipeline key decode");
    check(ka == kb && std::hash<K>{}(ka) == std::hash<K>{}(kb), "pipeline key");
    check(sa.Deserialize(a) && sb.Deserialize(b), "pipeline support decode");
    Serialization::Archive ea, eb;
    sa.Serialize(ea); sb.Serialize(eb);
    check(ea.TakeOff() == eb.TakeOff(), "pipeline parameters");
}

int main(int argc, char** argv) {
    try {
        if (argc > 2 && std::string(argv[1]) == "layout") {
            // Pairs follow GraphicsPipelineKey::stage_hashes slot order.
            std::vector<std::unique_ptr<Meta>> storage;
            std::vector<const Shader::Info*> left, right;
            check(argc >= 5 && (argc - 3) % 2 == 0, "stage pairs");
            for (int i = 3; i < argc; ++i) {
                const Shader::Info* info = nullptr;
                if (std::string(argv[i]) != "-") {
                    storage.push_back(std::make_unique<Meta>(read_file(argv[i])));
                    info = &storage.back()->info;
                }
                ((i-3)%2 == 0 ? left : right).push_back(info);
            }
            if (std::string(argv[2]) == "compute") {
                check(left.size() == 1 && left[0] && right[0], "compute stage");
                check(compute_layout(left[0],true) == compute_layout(right[0],true), "compute layout");
            } else {
                check(graphics_layout(left,true) == graphics_layout(right,true), "graphics layout");
            }
            return 0;
        }
        check(argc == 4, "usage: compare meta|key raw-a raw-b");
        if (std::string(argv[1]) == "sample-offset") {
            Vulkan::GraphicsPipeline::SerializationSupport s{};
            std::cout << 8 + sizeof(Vulkan::GraphicsPipelineKey) + sizeof(s.vertex_attributes)
                + sizeof(s.vertex_bindings) + sizeof(s.divisors)
                + offsetof(vk::PipelineMultisampleStateCreateInfo, rasterizationSamples);
        } else if (std::string(argv[1]) == "meta") {
            Meta a(read_file(argv[2])), b(read_file(argv[3]));
            compare_meta(a,b);
        } else {
            Serialization::Archive a{read_file(argv[2])}, b{read_file(argv[3])};
            auto kind = [](auto& ar) {
                Serialization::Reader r{ar};
                u32 v,k; r.Read(v); r.Read(k); check(v == 478 && k <= 1, "key header");
                return k;
            };
            auto k = kind(a); check(k == kind(b), "pipeline type");
            if (k) compare_key<Vulkan::ComputePipelineKey,Vulkan::ComputePipeline::SerializationSupport>(a,b);
            else compare_key<Vulkan::GraphicsPipelineKey,Vulkan::GraphicsPipeline::SerializationSupport>(a,b);
        }
        return 0;
    } catch (const std::exception& err) {
        std::cerr << err.what() << '\n';
        return 1;
    }
}
