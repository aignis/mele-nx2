// SPDX-License-Identifier: GPL-2.0-or-later
#pragma once
#include "video_core/renderer_vulkan/vk_common.h"
#include "common/serdes.h"
#include "core/memory.h"
#include "shader_recompiler/info.h"
#include "shader_recompiler/specialization.h"
#include "video_core/texture_cache/image_info.h"
#define XXH_INLINE_ALL
#include <xxhash.h>
#include <atomic>
#include <cstdio>
#include <filesystem>
#include <fstream>
#include <mutex>
#include <string>
#include <unordered_map>
namespace T235Trace {
inline constexpr unsigned MaxOps=4096;
inline std::atomic<unsigned> sequence{0};
inline thread_local unsigned current=0;
inline thread_local uint64_t resource_bytes=0;
inline std::mutex modules_mutex;
inline std::unordered_map<uint64_t,std::string> modules;
inline std::string Hash(const void* data,size_t size){auto h=XXH3_128bits(data,size);char s[33];std::snprintf(s,sizeof s,"%016llx%016llx",(unsigned long long)h.high64,(unsigned long long)h.low64);return s;}
inline std::filesystem::path Root(){const char* p=std::getenv("T235_TRACE_DIR");return p?p:"trace";}
inline void Save(const std::string& name,const void* ptr,size_t bytes){std::filesystem::create_directories(Root());std::ofstream f(Root()/name,std::ios::binary);f.write(static_cast<const char*>(ptr),bytes);if(!f)std::abort();}
inline void Blob(const char* kind,unsigned stage,const void* ptr,size_t bytes){if(!current)return;auto hash=Hash(ptr,bytes);auto name="op-"+std::to_string(current)+"-stage-"+std::to_string(stage)+"-"+kind+".bin";Save(name,ptr,bytes);std::fprintf(stderr,"T235_TRACE_BLOB op=%u stage=%u kind=%s bytes=%zu hash=%s file=%s\n",current,stage,kind,bytes,hash.c_str(),name.c_str());}
struct Scope {
 unsigned previous;
 template<class Regs> Scope(const char* kind,const Regs& regs):previous(current){auto id=++sequence;current=id<=MaxOps?id:0;resource_bytes=0;if(current){std::fprintf(stderr,"T235_TRACE_OP op=%u kind=%s\n",current,kind);Blob("regs",0,&regs,sizeof regs);}else if(id==MaxOps+1)std::fprintf(stderr,"T235_TRACE_SATURATED cap=%u\n",MaxOps);}
 ~Scope(){current=previous;}
};
inline uint64_t Handle(vk::ShaderModule m){return std::bit_cast<uint64_t>(static_cast<VkShaderModule>(m));}
inline void Module(vk::ShaderModule m,std::span<const u32> code){auto h=Hash(code.data(),code.size_bytes());{std::lock_guard lock(modules_mutex);modules[Handle(m)]=h;}Save("shader-"+h+".spv",code.data(),code.size_bytes());}
inline void Resource(const char* kind,unsigned stage,unsigned index,uint64_t address,uint64_t bytes){
 if(!current)return;
 const bool bounded=bytes<=64*1024*1024 && resource_bytes+bytes<=256*1024*1024;
 const bool mapped=bounded && bytes && Core::Memory::Instance()->IsValidMapping(address,bytes);
 std::string hash="unavailable";if(mapped){hash=Hash(reinterpret_cast<void*>(address),bytes);resource_bytes+=bytes;}
 std::fprintf(stderr,"T235_TRACE_INPUT op=%u stage=%u kind=%s index=%u address=%llx bytes=%llu complete=%u hash=%s provenance=CPU_guest_backing_not_GPU_readback\n",current,stage,kind,index,(unsigned long long)address,(unsigned long long)bytes,unsigned(mapped),hash.c_str());
}
inline void Stage(vk::ShaderModule module,const Shader::Info& info,const Shader::StageSpecialization& spec,std::span<const u32> code,std::span<const u32> userdata){
 if(!current)return;unsigned stage=unsigned(info.l_stage);std::string hash="missing";{std::lock_guard lock(modules_mutex);auto it=modules.find(Handle(module));if(it!=modules.end())hash=it->second;}
 std::fprintf(stderr,"T235_TRACE_STAGE op=%u stage=%u pgm_hash=%016llx spirv=%s\n",current,stage,(unsigned long long)info.pgm_hash,hash.c_str());
 Blob("gcn",stage,code.data(),code.size_bytes());Blob("userdata",stage,userdata.data(),userdata.size_bytes());Blob("flat",stage,info.flattened_ud_buf.data(),info.flattened_ud_buf.size()*4);Blob("srt",stage,info.srt_info.program.data(),info.srt_info.program.size()*4);
 Serialization::Archive a;spec.Serialize(a);auto bytes=a.TakeOff();Blob("specialization_native",stage,bytes.data(),bytes.size());
 for(unsigned i=0;i<info.buffers.size();++i){const auto& desc=info.buffers[i];if(desc.IsSpecial()){std::fprintf(stderr,"T235_TRACE_SPECIAL op=%u stage=%u index=%u type=%u\n",current,stage,i,unsigned(desc.buffer_type));continue;}auto sharp=desc.GetSharp(info);Resource("buffer",stage,i,sharp.base_address,sharp.GetSize());}
 for(unsigned i=0;i<info.images.size();++i){const auto& desc=info.images[i];auto sharp=desc.GetSharp(info);VideoCore::ImageInfo image(sharp,desc);Resource("image",stage,i,sharp.Address(),image.guest_size);}
 if(spec.fetch_shader_data){unsigned i=0;for(const auto& attr:spec.fetch_shader_data->attributes){auto sharp=attr.GetSharp(info);Resource("vertex",stage,i++,sharp.base_address,sharp.GetSize());}}
}
}
