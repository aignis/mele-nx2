// SPDX-License-Identifier: GPL-3.0-or-later
#include <filesystem>
#include <fstream>
#include <iostream>
#include <nlohmann/json.hpp>
#include "common/serdes.h"
#include "video_core/renderer_vulkan/vk_pipeline_serialization.h"
namespace Vulkan { bool LoadShaderMeta(Serialization::Archive&, Shader::Info&, std::optional<Shader::Gcn::FetchShaderData>&, Shader::StageSpecialization&,size_t&); }
using json=nlohmann::json;
std::vector<u8> payload(const std::filesystem::path& p){ std::ifstream f(p,std::ios::binary);f.seekg(80);return {std::istreambuf_iterator<char>(f),{}}; }
int main(int argc,char**argv){try {
 if(argc!=2)return 2;json out={{"keys",json::array()},{"meta",json::array()}};
 for(auto& f:std::filesystem::directory_iterator(argv[1])){
 auto ext=f.path().extension();if(ext!=".key" && ext!=".meta")continue;
 Serialization::Archive ar(payload(f.path()));
 if(ext==".key"){
 Serialization::Reader rd(ar);u32 version,compute;rd.Read(version);rd.Read(compute);if(version!=3)return 3;
 json row={{"file",f.path().filename().string()},{"version",version},{"kind",compute?"compute":"graphics"}};
 if(compute){Vulkan::ComputePipelineKey key;key.Deserialize(ar);row["stage_hashes"]={key.value};}
 else {Vulkan::GraphicsPipelineKey key;key.Deserialize(ar);row["stage_hashes"]=key.stage_hashes;row["attachments"]=key.num_color_attachments;row["samples"]=key.num_samples;row["mrt_mask"]=key.mrt_mask;row["vertex_formats"]=json::array();for(auto fmt:key.vertex_buffer_formats)row["vertex_formats"].push_back(int(fmt));}
 out["keys"].push_back(row);
 }else{
 Shader::Info info;Shader::StageSpecialization spec{};spec.info=&info;std::optional<Shader::Gcn::FetchShaderData> fetch;size_t idx{};
 if(!Vulkan::LoadShaderMeta(ar,info,fetch,spec,idx))return 4;
 out["meta"].push_back({{"file",f.path().filename().string()},{"program_hash",info.pgm_hash},{"permutation_index",idx},{"stage",int(info.stage)},{"logical_stage",int(info.l_stage)},{"has_fetch",bool(fetch)},{"flattened_ud_words",info.flattened_ud_buf.size()}});
 }
 }
 std::cout<<out.dump(2)<<std::endl;return 0;
 }catch(const std::exception&e){std::cerr<<e.what()<<std::endl;return 1;}}
