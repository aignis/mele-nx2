#include <fstream>
#include <iostream>
#include "common/serdes.h"
#include "shader_recompiler/info.h"
#include "shader_recompiler/specialization.h"
#include "shader_recompiler/frontend/fetch_shader.h"
#include "video_core/renderer_vulkan/vk_graphics_pipeline.h"
#include "video_core/renderer_vulkan/vk_compute_pipeline.h"
#include "native_serializers.inc"
int main(int argc,char**argv) {try {
 if(argc!=3) throw std::runtime_error("usage: decode meta|key payload");
 std::ifstream f(argv[2],std::ios::binary);
 std::vector<u8> data{std::istreambuf_iterator<char>(f),{}};
 Serialization::Archive ar{std::vector<u8>(data)}, encoded;
 const auto input_begin=ar.CurrPtr();
 Serialization::Reader rd{ar}; Serialization::Writer wr{encoded};
 u32 version;rd.Read(version);if(version!=478)throw std::runtime_error("serializer must be478");wr.Write(version);
 if(std::string(argv[1])=="meta") {
  u32 binary;u64 hash,idx;rd.Read(binary);rd.Read(hash);rd.Read(idx);
  if(binary!=478) throw std::runtime_error("binary version");wr.Write(binary);wr.Write(hash);wr.Write(idx);
  Shader::Info info{}; Shader::StageSpecialization spec{};spec.info=&info;
  if(!spec.Deserialize(ar)||!info.Deserialize(ar)) throw std::runtime_error("metadata deserialize");
  spec.Serialize(encoded);info.Serialize(encoded);
  if(const char* dump=std::getenv("T985_META_STATE")) {
   std::ofstream out(dump,std::ios::binary);u64 n=info.flattened_ud_buf.size();out.write((char*)&n,8);out.write((char*)info.flattened_ud_buf.data(),n*4);n=info.srt_info.program.size();out.write((char*)&n,8);out.write((char*)info.srt_info.program.data(),n*4);
  }

  std::cout<<"{\"permutation_hash\":"<<hash<<",\"permutation_index\":"<<idx<<",\"program_hash\":"<<info.pgm_hash<<",\"stage\":"<<int(info.stage)<<",\"logical_stage\":"<<int(info.l_stage)<<",\"userdata_dwords\":"<<info.flattened_ud_buf.size()<<",\"srt_dwords\":"<<info.srt_info.program.size()<<"}"<<std::endl;
 } else {
  u32 compute;rd.Read(compute);wr.Write(compute);
  std::cout<<"{\"compute\":"<<compute<<",\"references\":[";
  if(compute==1){Vulkan::ComputePipelineKey key{};key.Deserialize(ar);key.Serialize(encoded);Vulkan::ComputePipeline::SerializationSupport s{};s.Deserialize(ar);s.Serialize(encoded);std::cout<<key.value;}
  else if(compute==0){Vulkan::GraphicsPipelineKey key{};key.Deserialize(ar);key.Serialize(encoded);Vulkan::GraphicsPipeline::SerializationSupport s{};s.Deserialize(ar);s.Serialize(encoded);bool comma=false;for(auto hash:key.stage_hashes){if(comma)std::cout<<",";std::cout<<hash;comma=true;}}
  else throw std::runtime_error("pipeline kind");
  std::cout<<"]}"<<std::endl;
 }
 // Writer478 can reserve one byte beyond its final cursor. Accept only its exact
 // reconstructed allocation, contents AND consumed length; never strip padding.
 const auto input_end=ar.CurrPtr();
 const auto output_end=encoded.CurrPtr();
 const size_t consumed=input_end-input_begin;
 auto roundtrip=encoded.TakeOff();
 const size_t written=output_end-roundtrip.data();
 // Archive does not expose its base; preserve it before parsing instead.
 if(consumed!=written||roundtrip!=data) {
  std::cerr<<"roundtrip sizes input="<<data.size()<<" output="<<roundtrip.size()<<" eof="<<ar.IsEoS()<<" differences:";
  unsigned count=0;for(size_t i=0;i<std::min(data.size(),roundtrip.size());++i)if(data[i]!=roundtrip[i]){if(count++<16)std::cerr<<" "<<i<<":"<<unsigned(data[i])<<"->"<<unsigned(roundtrip[i]);}
  std::cerr<<" count="<<count<<std::endl;throw std::runtime_error("serializer roundtrip mismatch");
 }
 return 0;
 }catch(const std::exception&e){std::cerr<<e.what()<<std::endl;return 1;}}
