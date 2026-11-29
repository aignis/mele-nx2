#include <fstream>
#include <iostream>
#include "common/serdes.h"
#include "shader_recompiler/info.h"
#include "shader_recompiler/specialization.h"
#include "video_core/renderer_vulkan/vk_compute_pipeline.h"
#include "t235_shader_package.h"
extern "C" const char* lift_session_build(){return "690311ac446140b803cb826b8bdc3dd9";}
namespace Serialization {static constexpr u32 PipelineKeyVersion=478;}
static std::filesystem::path output;
struct CaptureDB {
 static CaptureDB& Instance(){static CaptureDB d;return d;}
 bool IsOpened(){return true;}
 void Save(int,const std::string& name,std::vector<u8> data){if(!T8::Cache::Write(output/(name+".key"),data.data(),data.size()))throw std::runtime_error("key write");}
};
namespace Generator {
using Vulkan::ComputePipelineKey; using Vulkan::ComputePipeline;
void RegisterPipelineData(const ComputePipelineKey& key,
                          ComputePipeline::SerializationSupport& sdata) {
    if (!CaptureDB::Instance().IsOpened()) {
        return;
    }

    Serialization::Archive ar{};
    Serialization::Writer pldata{ar};

    pldata.Write(Serialization::PipelineKeyVersion);
    pldata.Write(u32{1}); // compute

    key.Serialize(ar);
    sdata.Serialize(ar);

    CaptureDB::Instance().Save(0,
                                       fmt::format("c_{:#018x}", key.value), ar.TakeOff());
}

}
static void need(bool b,const char* why){if(!b)throw std::runtime_error(why);}
int main(int argc,char**argv){try{
 need(argc==4,"usage: tool generate|read generation-or-package metadata-filename");
 auto dir=std::filesystem::path(argv[2]);std::vector<u8> meta;need(T8::Cache::Read(dir/argv[3],meta),"meta envelope");
 Serialization::Archive ar{std::move(meta)};Serialization::Reader rd{ar};u32 v,b;u64 ph,idx;rd.Read(v);rd.Read(b);rd.Read(ph);rd.Read(idx);need(v==478&&b==478,"versions");
 Shader::Info info{};Shader::StageSpecialization spec{};spec.info=&info;need(spec.Deserialize(ar)&&info.Deserialize(ar),"meta parse");need(info.stage==Shader::Stage::Compute&&info.l_stage==Shader::LogicalStage::Compute,"compute only");
 auto keyname=fmt::format("c_{:#018x}.key",ph);
 if(std::string(argv[1])=="generate"){
  output=dir;Vulkan::ComputePipelineKey key{ph};Vulkan::ComputePipeline::SerializationSupport support{};Generator::RegisterPipelineData(key,support);
 }else{
  std::vector<u8> profile;need(T8::Cache::Read(dir/"profile.bin",profile),"profile read");setenv("ME1_T8_SHADER_PACKAGE",dir.c_str(),1);T235::Open(profile.data(),profile.size());need(!T235::package.empty(),"package rejected");
  auto known=std::filesystem::path("/writable")/keyname;need(T235::Select(known)==dir/keyname,"known selection");auto unknown=std::filesystem::path("/writable/c_0xffffffffffffffff.key");need(T235::Select(unknown)==unknown,"unknown selection");
  std::vector<u8> payload;need(T8::Cache::Read(T235::Select(known),payload),"key read");Serialization::Archive ka{std::move(payload)};Serialization::Reader kr{ka};u32 version,compute;kr.Read(version);kr.Read(compute);need(version==478&&compute==1,"key schema");Vulkan::ComputePipelineKey key{};Vulkan::ComputePipeline::SerializationSupport support{};need(key.Deserialize(ka)&&support.Deserialize(ka)&&key.value==ph,"consumer key reference");
  std::vector<u8> spv;need(T8::Cache::Read(dir/fmt::format("{:#018x}_{}.spv",info.pgm_hash,idx),spv),"referenced SPIRV");need(spv.size()>=20&&*(const u32*)spv.data()==0x07230203,"SPIRV magic");
 }
 std::cout<<"PASS "<<argv[1]<<" key="<<keyname<<" stage=compute permutation="<<idx<<" GPU=not_tested\n";return 0;
 }catch(const std::exception&e){std::cerr<<e.what()<<std::endl;return 1;}}
