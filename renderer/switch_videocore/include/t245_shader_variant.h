// SPDX-License-Identifier: GPL-3.0-or-later
#pragma once
#include "common/hash.h"
#include "common/serdes.h"
#include "shader_recompiler/specialization.h"
#include "t235_shader_package.h"
namespace Vulkan {
bool LoadShaderMeta(Serialization::Archive&,Shader::Info&,std::optional<Shader::Gcn::FetchShaderData>&,Shader::StageSpecialization&,size_t&);
}
namespace T245 {
inline constexpr size_t GuardBindingsOffset=3*sizeof(u32)+sizeof(u64)+sizeof(size_t);
inline std::vector<u8> Guard(const Shader::Info& info,const Shader::RuntimeInfo& runtime,std::span<const u32> code,size_t permutation,const Shader::Backend::Bindings& start) {
 Serialization::Archive archive;Serialization::Writer w{archive};
 w.Write(u32{1});w.Write(u32(info.stage));w.Write(u32(info.l_stage));w.Write(info.pgm_hash);w.Write(permutation);w.Write(start);w.Write(runtime);w.Write(code.size());
 const auto digest=XXH3_128bits(code.data(),code.size_bytes());w.Write(digest.low64);w.Write(digest.high64);return archive.TakeOff();
}
inline std::string Hex(u64 value){char name[32];std::snprintf(name,sizeof(name),"0x%016llx",(unsigned long long)value);return name;}
inline std::vector<u8> Meta(const Shader::Info& info,const Shader::StageSpecialization& spec,u64 hash,size_t permutation) {
 Serialization::Archive archive;Serialization::Writer w{archive};w.Write(u32{3});w.Write(u32{3});w.Write(hash);w.Write(permutation);spec.Serialize(archive);info.Serialize(archive);return archive.TakeOff();
}
inline bool TryLoad(Shader::Info& info,Shader::RuntimeInfo& runtime,const Shader::Profile& profile,std::span<const u32> code,size_t permutation,Shader::Backend::Bindings& bindings,std::vector<u32>& spv,std::string* diagnostic=nullptr) {
 const auto reject=[&](const char* reason){if(diagnostic)*diagnostic=reason;if(!T235::package.empty())std::fprintf(stderr,"T245_VARIANT rejected=%s hash=%llx fallback=translate\n",reason,(unsigned long long)info.pgm_hash);return false;};
 if(T235::package.empty())return reject("package-identity-profile-integrity");
 std::vector<u8> guard,meta,binary;
 if(!T8::Cache::Read(T235::package/"variant.bin",guard) || guard!=Guard(info,runtime,code,permutation,bindings))return reject("variant-state-or-bindings");
 const auto hash=HashCombine(info.pgm_hash,u64(permutation));const auto meta_name=Hex(hash)+".meta";const auto binary_name=Hex(info.pgm_hash)+"_"+std::to_string(permutation)+".spv";
 if(!T235::files.contains(meta_name) || !T235::files.contains(binary_name) || !T8::Cache::Read(T235::package/meta_name,meta) || !T8::Cache::Read(T235::package/binary_name,binary))return reject("variant-blobs");
 const auto original=meta;Serialization::Archive archive{std::move(meta)};Shader::Info loaded;Shader::StageSpecialization spec;std::optional<Shader::Gcn::FetchShaderData> fetch;size_t index{};
 if(!Vulkan::LoadShaderMeta(archive,loaded,fetch,spec,index) || loaded.pgm_hash!=info.pgm_hash || loaded.stage!=info.stage || loaded.l_stage!=info.l_stage || index!=permutation || binary.size()<20 || binary.size()%4 || std::memcmp(binary.data(),"\x03\x02\x23\x07",4))return reject("meta-version-stage-abi");
 // The native writer preallocates some trailing bytes. Require its complete canonical output,
 // rather than accepting arbitrary tails or rejecting its own format on IsEoS().
 if(Meta(loaded,spec,hash,index)!=original)return reject("noncanonical-metadata");
 loaded.pgm_base=info.pgm_base;loaded.user_data=info.user_data;loaded.RefreshFlatBuf();spec.info=&loaded;
 const Shader::StageSpecialization current(loaded,runtime,profile,bindings);
 if(!(current==spec) || spec.start!=bindings)return reject("specialization-or-bindings");
 loaded.AddBindings(bindings);runtime=spec.runtime_info;spv.resize(binary.size()/4);std::memcpy(spv.data(),binary.data(),binary.size());info=std::move(loaded);
 if(diagnostic)*diagnostic="none";std::fprintf(stderr,"T245_VARIANT hit hash=%llx translation=avoided\n",(unsigned long long)info.pgm_hash);return true;
}
}
