// T1009: canonicalize padding only in serialized active SamplerResource objects.
#pragma once
#include <array>
#include <cstring>
#include <cstddef>
#include <stdexcept>
static void CanonicalSamplers(std::vector<u8>& bytes, const Shader::Info& info) {
 using S = Shader::SamplerResource;
 static_assert(std::is_standard_layout_v<S>);
 std::array<u8,sizeof(S)> mask{};
 auto member=[&](size_t at,size_t size){if(at+size>mask.size())throw std::runtime_error("sampler layout bounds");std::fill_n(mask.begin()+at,size,0xff);};
 member(offsetof(S,sharp_idx),sizeof(S::sharp_idx));
 member(offsetof(S,inline_sampler),sizeof(S::inline_sampler));
 S flags; std::memset(&flags,0,sizeof(flags));
 flags.is_inline_sampler=1;flags.associated_image=15;flags.disable_aniso=1;
 const auto* fb=reinterpret_cast<const u8*>(&flags);
 size_t flag_bytes=0;
 for(size_t j=0;j<mask.size();++j)if(fb[j]){if(mask[j]||fb[j]!=0x3f)throw std::runtime_error("unexpected sampler flag layout");mask[j]=fb[j];++flag_bytes;}
 if(flag_bytes!=1)throw std::runtime_error("sampler flag byte missing");
 if(bytes.size()<sizeof(Shader::InfoPersistent))throw std::runtime_error("short persistent info");
 for(const auto& sampler:info.samplers) {
  const auto at=reinterpret_cast<const u8*>(&sampler)-reinterpret_cast<const u8*>(&info);
  if(at<0||size_t(at)+sizeof(S)>sizeof(Shader::InfoPersistent))throw std::runtime_error("sampler outside persistent info");
  for(size_t j=0;j<mask.size();++j)bytes[at+j]&=mask[j];
 }
}
static std::vector<u8> CanonicalInfo(const Shader::Info& info) {
 Serialization::Archive ar; info.Serialize(ar); auto bytes=ar.TakeOff(); CanonicalSamplers(bytes,info);return bytes;
}
static void CheckCanonicalization(const Shader::Info& info) {
 if(info.samplers.empty())throw std::runtime_error("canonical sampler test needs active sampler");
 auto bytes=CanonicalInfo(info);
 Serialization::Archive ar{std::vector<u8>(bytes)};Shader::Info restored{};
 if(!restored.Deserialize(ar)||!ar.IsEoS()||CanonicalInfo(restored)!=bytes)throw std::runtime_error("canonical478 roundtrip");
 if(!info.samplers.empty()) {
  auto changed=bytes;
  auto offset=reinterpret_cast<const u8*>(&info.samplers[0])-reinterpret_cast<const u8*>(&info)+offsetof(Shader::SamplerResource,sharp_idx);
  changed.at(offset)^=1; CanonicalSamplers(changed,info);
  if(changed==bytes)throw std::runtime_error("sharp_idx lost by canonicalization");
 }
}
