#include <sys/mman.h>
#include <fstream>
#include <iostream>
#include "common/serdes.h"
#include "shader_recompiler/info.h"
#include "shader_recompiler/specialization.h"
#include "shader_recompiler/frontend/fetch_shader.h"
#include "shader_recompiler/recompiler.h"
#include "shader_recompiler/backend/spirv/emit_spirv.h"
#include "t8_cache_io.h"
#include "shader_serializers.inc"
#include "canonical_sampler.h"

extern "C" const char* lift_session_build(){return "bf9c18d44d1ea0764d7712ab34a10a88";}
void require(bool ok,const char* why){if(!ok)throw std::runtime_error(why);}
std::vector<u8> raw(const char* path){std::ifstream f(path,std::ios::binary);require(bool(f),"open input");return {std::istreambuf_iterator<char>(f),{}};}
int main(int argc,char** argv){try {
 require(argc==6,"usage: produce profile meta key guest-code generation");
 std::vector<u8> profile,meta,key;
 require(T8::Cache::Read(argv[1],profile)&&profile.size()==sizeof(Shader::Profile),"native83 Profile");
 require(T8::Cache::Read(argv[2],meta),"native83 metadata");require(T8::Cache::Read(argv[3],key),"native83 key");
 Shader::Profile target{};memcpy(&target,profile.data(),sizeof(target));
 Serialization::Archive ma{std::move(meta)},ka{std::move(key)};Serialization::Reader mr{ma},kr{ka};
 u32 mv,bv,kv,kind;u64 ph,idx,khash;mr.Read(mv);mr.Read(bv);mr.Read(ph);mr.Read(idx);kr.Read(kv);kr.Read(kind);kr.Read(khash);
 require(mv==478&&bv==478&&kv==478&&kind==1&&khash==ph&&idx==0&&ka.IsEoS(),"closed native478 compute permutation0 required");
 Shader::Info saved{};Shader::StageSpecialization spec{};spec.info=&saved;
 require(spec.Deserialize(ma)&&saved.Deserialize(ma)&&ma.IsEoS(),"native state decode");
 require(saved.stage==Shader::Stage::Compute&&saved.l_stage==Shader::LogicalStage::Compute,"compute state required");
 require(saved.pgm_hash==0x55031cc,"unsupported program; supply a separate witnessed producer case");
 require(saved.flattened_ud_buf.size()>=16,"userdata missing");
 T8::guest_size=3584ull*1024*1024;T8::guest_base=(unsigned char*)mmap(nullptr,T8::guest_size,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_ANONYMOUS|MAP_NORESERVE,-1,0);
 require(T8::guest_base!=MAP_FAILED,"sparse guest state arena");
 // Only direct UD-pointer SRTs have a complete read witness in the saved flat table.
 const auto& program=saved.srt_info.program;size_t pc=0;u64 cur=0;bool active=false;bool ended=false;
 std::vector<std::pair<u64,u32>> witness;
 auto next=[&](){require(pc<program.size(),"truncated SRT");return program[pc++];};
 while(pc<program.size()){
  auto op=Shader::SrtOp(next());
  if(op==Shader::SrtOp::End){require(!active&&pc==program.size(),"SRT ending");ended=true;break;}
  if(op==Shader::SrtOp::PushPtrUd){require(!active,"nested SRT unsupported");auto reg=next();require(reg+1<16,"UD range");cur=(u64(saved.flattened_ud_buf[reg])|(u64(saved.flattened_ud_buf[reg+1])<<32))&0xffffffffffffull;active=true;}
  else if(op==Shader::SrtOp::CopyImm){require(active,"SRT pointer missing");auto off=next(),out=next();require(out<saved.flattened_ud_buf.size(),"SRT output");u64 addr=cur+u64(off)*4;require(addr>0&&addr+4<=T8::guest_size,"SRT address outside arena");auto value=saved.flattened_ud_buf[out];
   for(auto [at,v]:witness)if(at==addr)require(v==value,"conflicting saved state");
   memcpy(T8::GuestToHost(addr,4),&value,4);T8::mapped.push_back({addr,addr+4});witness.emplace_back(addr,value);
  }else if(op==Shader::SrtOp::PopPtr){require(active,"SRT stack");active=false;cur=0;}
  else throw std::runtime_error("SRT needs additional pointer-state capture");
 }
 require(ended,"SRT End missing");
 auto bytes=raw(argv[4]);require(!bytes.empty()&&bytes.size()%4==0,"guest code size");std::vector<u32> code(bytes.size()/4);memcpy(code.data(),bytes.data(),bytes.size());
 // Native478 writes the entire persistent object, including unused inline capacity.
 // Clear backing storage before construction so those bytes cannot depend on host stack history.
 alignas(Shader::Info) unsigned char info_storage[sizeof(Shader::Info)]{};
 auto* info_ptr=std::construct_at(reinterpret_cast<Shader::Info*>(info_storage));
 struct InfoGuard {Shader::Info* p;~InfoGuard(){std::destroy_at(p);}} info_guard{info_ptr};
 auto& info=*info_ptr;info.stage=saved.stage;info.l_stage=saved.l_stage;info.pgm_hash=saved.pgm_hash;info.user_data=std::span(saved.flattened_ud_buf.data(),16);info.pgm_base=0;
 auto runtime=spec.runtime_info;auto binding=spec.start;Shader::Pools pools;
 auto ir=Shader::TranslateProgram(code,pools,info,runtime,target);
 require(info.srt_info.program==saved.srt_info.program&&info.flattened_ud_buf==saved.flattened_ud_buf,"regenerated state differs from complete SRT witness");
 auto spv=Shader::Backend::SPIRV::EmitSPIRV(target,runtime,ir,binding);
 Shader::StageSpecialization regenerated(info,runtime,target,spec.start);
 require(regenerated.runtime_info==spec.runtime_info&&regenerated.start==spec.start,"runtime/binding changed");
 require(regenerated.buffers.size()==spec.buffers.size()&&regenerated.images.size()==spec.images.size()&&regenerated.samplers.size()==spec.samplers.size()&&regenerated==spec&&spec==regenerated,"specialization mismatch");
 Serialization::Archive generated_meta;Serialization::Writer mw{generated_meta};mw.Write(mv);mw.Write(bv);mw.Write(ph);mw.Write(idx);regenerated.Serialize(generated_meta);
 CheckCanonicalization(info);
 auto canonical=CanonicalInfo(info); Serialization::Archive canonical_ar{std::move(canonical)};generated_meta.Merge(canonical_ar);
 Serialization::Archive generated_key;Serialization::Writer kw{generated_key};kw.Write(kv);kw.Write(kind);kw.Write(ph);
 std::filesystem::path generation=argv[5];require(!std::filesystem::exists(generation),"fresh generation required");std::filesystem::create_directory(generation);
 auto write=[&](const std::string& name,const void* ptr,size_t size){require(T8::Cache::Write(generation/name,ptr,size),"native Write failed");};
 char metaname[64],spvname[64],keyname[64];snprintf(metaname,sizeof(metaname),"0x%016llx.meta",(unsigned long long)ph);snprintf(spvname,sizeof(spvname),"0x%016llx_0.spv",(unsigned long long)info.pgm_hash);snprintf(keyname,sizeof(keyname),"c_0x%016llx.key",(unsigned long long)ph);
 auto mb=generated_meta.TakeOff(),kb=generated_key.TakeOff();write("profile.bin",&target,sizeof(target));write(metaname,mb.data(),mb.size());write(spvname,spv.data(),spv.size()*4);write(keyname,kb.data(),kb.size());
 std::cout<<"generated one native83 compute variant; SPIRV words="<<spv.size()<<" SRT witnessed reads="<<witness.size()<<std::endl;
 return 0;
 }catch(const std::exception& e){std::cerr<<e.what()<<std::endl;return 1;}}
