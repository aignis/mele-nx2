// SPDX-License-Identifier: GPL-2.0-or-later
// Coherent f952 translation of frozen inline-buffer GCN request; no shader substitutions.
#include "guest_memory.h"
#include "shader_recompiler/backend/spirv/emit_spirv.h"
#include "shader_recompiler/info.h"
#include "shader_recompiler/recompiler.h"
#include "video_core/amdgpu/regs.h"
#include "video_core/buffer_cache/buffer_cache.h"
#include <xxhash.h>
#include <nlohmann/json.hpp>
#include <array>
#include <cstdio>
#include <fstream>
#include <span>
#include <stdexcept>
#include <vector>
struct CaseReader {
    std::vector<uint8_t> bytes;
    size_t pos = 0;
    explicit CaseReader(const char *name) {
        std::ifstream f(name, std::ios::binary | std::ios::ate);
        auto n = f.tellg();
        if (!f || n < 0 || n > 4 * 1024 * 1024)
            throw std::runtime_error("case size");
        bytes.resize(size_t(n));
        f.seekg(0);
        f.read((char *)bytes.data(), bytes.size());
    }
    void Take(void *dst, size_t n) {
        if (n > bytes.size() - pos)
            throw std::runtime_error("case truncated");
        memcpy(dst, bytes.data() + pos, n);
        pos += n;
    }
    uint32_t U32() {
        uint32_t v;
        Take(&v, 4);
        return v;
    }
    uint64_t U64() {
        uint64_t v;
        Take(&v, 8);
        return v;
    }
    std::string Str() {
        auto n = U32();
        if (n > 4096 || n > bytes.size() - pos)
            throw std::runtime_error("case string");
        std::string s((char *)bytes.data() + pos, n);
        pos += n;
        return s;
    }
};

template<class T>void put(std::ofstream& f,const T& value){f.write(reinterpret_cast<const char*>(&value),sizeof(value));if(!f)throw std::runtime_error("export write");}
int main(int argc,char** argv){
 setvbuf(stdout,nullptr,_IONBF,0);
 try{
  if(argc!=4)throw std::runtime_error("usage: f952-gcn-export request.me1req constant.bin dispatch.json");
  CaseReader reader(argv[1]);const auto key=reader.Str();reader.Str();reader.Str();reader.Str();
  if(reader.U32()!=6||reader.U32()!=5)throw std::runtime_error("request stage");reader.U32();
  AmdGpu::Regs regs{};auto n=reader.U32();if(n!=AmdGpu::Regs::NumRegs)throw std::runtime_error("regs layout");reader.Take(regs.reg_array.data(),n*4);
  auto& cs=regs.cs_program;const uint64_t code_addr=cs.Address<uint64_t>();
  n=reader.U32();if(n>4096)throw std::runtime_error("read count");
  std::shared_ptr<std::vector<uint8_t>> code;
  for(uint32_t i=0;i<n;++i){auto address=reader.U64();auto size=reader.U32();auto ok=reader.U32();if(size>1024*1024)throw std::runtime_error("read length");
   if(ok){auto data=std::make_shared<std::vector<uint8_t>>(size);reader.Take(data->data(),size);if(address==code_addr&&size>8){if(code)throw std::runtime_error("duplicate code");code=data;}}}
  if(!code||code->size()%4||reader.pos!=reader.bytes.size())throw std::runtime_error("bounded code missing");
  nlohmann::json captured;std::ifstream capture_dispatch(argv[3]);if(!(capture_dispatch>>captured))throw std::runtime_error("dispatch transcript");
  if(captured.at("code_guest").get<uint64_t>()!=code_addr)throw std::runtime_error("dispatch code provenance");
  const auto grid=captured.at("dims").get<std::array<uint32_t,3>>();if(!grid[0]||grid[1]!=1||grid[2]!=1)throw std::runtime_error("copy oracle requires captured X grid");
  if(cs.num_thread_x.full!=64||cs.num_thread_y.full!=1||cs.num_thread_z.full!=1)throw std::runtime_error("fixture workgroup requires explicit oracle");
  Me1::GuestMemory guest;guest.Map(code_addr,code);auto bytes=guest.Translate(code_addr,code->size());
  Shader::ShaderParams params{.user_data=cs.user_data,.code={reinterpret_cast<const uint32_t*>(bytes.data()),bytes.size()/4},.hash=XXH3_64bits(bytes.data(),bytes.size())};
  Shader::Info info(Shader::Stage::Compute,Shader::LogicalStage::Compute,params);info.pgm_base=code_addr;
  Shader::RuntimeInfo runtime{};runtime.Initialize(Shader::Stage::Compute);runtime.num_user_data=cs.settings.num_user_regs;runtime.num_allocated_vgprs=cs.settings.num_vgprs*4;
  runtime.cs_info.workgroup_size={cs.num_thread_x.full,cs.num_thread_y.full,cs.num_thread_z.full};runtime.cs_info.tgid_enable={cs.IsTgidEnabled(0),cs.IsTgidEnabled(1),cs.IsTgidEnabled(2)};runtime.cs_info.shared_memory_size=cs.SharedMemSize();
  Shader::Profile profile{};profile.supported_spirv=0x00010600;profile.subgroup_size=32;profile.max_shared_memory_size=49152;profile.support_int64=true;profile.needs_buffer_offsets=false;
  Shader::Pools pools;auto program=Shader::TranslateProgram(params.code,pools,info,runtime,profile);
  unsigned raw_const_reads=0;
  for(auto* block:program.post_order_blocks)for(auto& inst:block->Instructions())if(inst.GetOpcode()==Shader::IR::Opcode::ReadConst)++raw_const_reads;
  if(raw_const_reads)throw std::runtime_error("raw guest ReadConst outside inline compiler cut");
  if(info.translation_failed||info.srt_info.walker_func||!info.images.empty()||!info.samplers.empty()||info.uses_dma)throw std::runtime_error("outside inline buffer GCN cut");
  info.RefreshFlatBuf();Shader::Backend::Bindings bindings{};auto spv=Shader::Backend::SPIRV::EmitSPIRV(profile,runtime,program,bindings);
  std::ofstream shader("gcn-original.spv",std::ios::binary);shader.write(reinterpret_cast<const char*>(spv.data()),spv.size()*4);shader.close();
  Shader::PushData push{};Shader::Backend::Bindings push_bindings{};info.PushUd(push_bindings,push);
  std::ofstream resource_file("gcn-resources.bin",std::ios::binary);resource_file.write("E3GCN002",8);uint32_t count=uint32_t(info.buffers.size()),push_size=sizeof(push);put(resource_file,count);put(resource_file,push_size);resource_file.write(reinterpret_cast<const char*>(grid.data()),sizeof(grid));resource_file.write(reinterpret_cast<const char*>(&push),sizeof(push));
  constexpr uint64_t end=VideoCore::BufferCache::CACHING_NUMPAGES*VideoCore::BufferCache::CACHING_PAGESIZE;
  uint64_t total=0;unsigned input_count=0,output_count=0;
  for(const auto& resource:info.buffers){
   uint64_t address=0;std::vector<uint8_t> data;uint32_t flags=resource.is_written?1:0;
   if(resource.buffer_type==Shader::BufferType::Flatbuf){flags|=2;data.resize(info.flattened_ud_buf.size()*4);memcpy(data.data(),info.flattened_ud_buf.data(),data.size());}
   else if(!resource.IsSpecial()){
    auto sharp=resource.GetSharp(info);address=sharp.base_address;const uint64_t size=sharp.GetSize();
    if(!size||address>=end||size>end-address||size>16*1024*1024)throw std::runtime_error("resource outside guest domain/budget");data.resize(size);
    if(resource.is_written){std::fill(data.begin(),data.end(),0xcd);++output_count;}
    else if(size>4096){for(size_t j=0;j<size;++j)data[j]=uint8_t((j*37+11)^(j>>8));++input_count;}
    else {std::ifstream f(argv[2],std::ios::binary);if(!f.read(reinterpret_cast<char*>(data.data()),size))throw std::runtime_error("constant file");}
   }else throw std::runtime_error("unsupported special resource");
   if(data.empty()||(total+=data.size())>64*1024*1024)throw std::runtime_error("resource budget");
   put(resource_file,flags);put(resource_file,address);const uint64_t size=data.size();put(resource_file,size);resource_file.write(reinterpret_cast<const char*>(data.data()),size);
   printf("GCN_RESOURCE binding=%u guest=0x%llx bytes=%llu flags=%u\n",unsigned(&resource-&info.buffers[0]),(unsigned long long)address,(unsigned long long)size,flags);
  }
  if(input_count!=1||output_count!=1)throw std::runtime_error("copy oracle resource arity");
  printf("F952_GCN_EXPORT_PASS code_hash=0x%llx code_bytes=%zu resources=%u resource_bytes=%llu SPIRV=1.6 subgroup=32 workgroup=64,1,1 dispatch=%u,%u,%u direct_memory_access=0 raw_ReadConst=0 needs_buffer_offsets=0\n",(unsigned long long)params.hash,bytes.size(),count,(unsigned long long)total,grid[0],grid[1],grid[2]);
  return 0;
 }catch(const std::exception& e){printf("F952_GCN_EXPORT_FAIL %s\n",e.what());return 1;}
}
