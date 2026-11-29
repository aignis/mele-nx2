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
 require(argc==5,"usage: produce-stage profile meta guest-code generation");
 std::vector<u8> profile,meta,key;
 require(T8::Cache::Read(argv[1],profile)&&profile.size()==sizeof(Shader::Profile),"native83 Profile");
 require(T8::Cache::Read(argv[2],meta),"native83 metadata");
 Shader::Profile target{};memcpy(&target,profile.data(),sizeof(target));
 Serialization::Archive ma{std::move(meta)};const auto* begin=ma.CurrPtr();Serialization::Reader mr{ma};
 u32 mv,bv;u64 ph,idx;mr.Read(mv);mr.Read(bv);mr.Read(ph);mr.Read(idx);
 require(mv==478&&bv==478,"native478 required");
 Shader::Info saved{};Shader::StageSpecialization spec{};spec.info=&saved;
 require(spec.Deserialize(ma)&&saved.Deserialize(ma),"native state decode");
 Serialization::Archive rebuilt;Serialization::Writer rw{rebuilt};rw.Write(mv);rw.Write(bv);rw.Write(ph);rw.Write(idx);spec.Serialize(rebuilt);saved.Serialize(rebuilt);
 const size_t used=ma.CurrPtr()-begin;const auto* end=rebuilt.CurrPtr();auto exact=rebuilt.TakeOff();auto original=ma.TakeOff();
 require(used==size_t(end-exact.data())&&exact==original,"exact writer478 reconstruction");
 require(saved.pgm_hash==797318503ull||saved.pgm_hash==4291212089ull,"unsupported program; supply a separate witnessed producer case");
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
 auto bytes=raw(argv[3]);require(!bytes.empty()&&bytes.size()%4==0,"guest code size");std::vector<u32> code(bytes.size()/4);memcpy(code.data(),bytes.data(),bytes.size());
 // Native478 writes the entire persistent object, including unused inline capacity.
 // Clear backing storage before construction so those bytes cannot depend on host stack history.
 alignas(Shader::Info) unsigned char info_storage[sizeof(Shader::Info)]{};
 auto* info_ptr=std::construct_at(reinterpret_cast<Shader::Info*>(info_storage));
 struct InfoGuard {Shader::Info* p;~InfoGuard(){std::destroy_at(p);}} info_guard{info_ptr};
 auto& info=*info_ptr;info.stage=saved.stage;info.l_stage=saved.l_stage;info.pgm_hash=saved.pgm_hash;info.user_data=std::span(saved.flattened_ud_buf.data(),16);info.pgm_base=0;
 auto runtime=spec.runtime_info;auto binding=spec.start;Shader::Pools pools;
 auto ir=Shader::TranslateProgram(code,pools,info,runtime,target);
 require(info.srt_info.program==saved.srt_info.program&&info.flattened_ud_buf==saved.flattened_ud_buf,"regenerated state differs from complete SRT witness");
 // Fetch code is independent of SRT resource reads. Use preserved corpus bytes
 // only at the exact saved guest pointer, and verify native specialization below.
 if(info.has_fetch_shader){
  auto base=info.fetch_shader_sgpr_base;require(base+1<16,"fetch SGPR range");u64 address=0;memcpy(&address,&info.flattened_ud_buf[base],8);
  const char* ranges=std::getenv("T985_RANGES");const char* capture=std::getenv("T985_CAPTURE");require(ranges&&capture,"fetch corpus inputs missing");
  std::ifstream table(ranges);u64 guest,size,offset;bool found=false;
  while(table>>guest>>size>>offset){if(address<guest||address>=guest+size)continue;
   u64 count=std::min<u64>(65536,guest+size-address);require(address+count<=T8::guest_size,"fetch outside arena");
   std::ifstream input(capture,std::ios::binary);input.seekg(offset+address-guest);input.read((char*)T8::GuestToHost(address,count),count);require(u64(input.gcount())==count,"fetch corpus read");T8::mapped.push_back({address,address+count});found=true;break;
  }require(found,"saved fetch pointer absent from preserved corpus");
 }
 // T1022: fetch attributes describe additional memory reads outside the SRT program.
 // Parse the real fetch code, derive each address from UD, and import exact corpus bytes.
 if(info.has_fetch_shader){
  info.user_data=std::span(info.flattened_ud_buf.data(),16);
  Shader::StageSpecialization before(info,spec.runtime_info,target,spec.start);
  for(size_t i=0;i<std::min(before.vs_attribs.size(),spec.vs_attribs.size());++i){
   const auto& a=before.vs_attribs[i];const auto& b=spec.vs_attribs[i];
   if(a.divisor!=b.divisor){std::cerr<<"first effective divergence vs_attribs["<<i<<"].divisor "<<a.divisor<<"/"<<b.divisor<<std::endl;break;}
   if(a.num_class!=b.num_class){std::cerr<<"first effective divergence vs_attribs["<<i<<"].num_class "<<int(a.num_class)<<"/"<<int(b.num_class)<<std::endl;break;}
   if(a.dst_select!=b.dst_select){std::cerr<<"first effective divergence vs_attribs["<<i<<"].dst_select"<<std::endl;break;}
  }
  const auto fetch=Shader::Gcn::ParseFetchShader(info);require(bool(fetch),"fetch parse");
  for(const auto& attribute:fetch->attributes){
   if(attribute.sgpr_base==Shader::IR::NumScalarRegs)continue; // inline UD is already witnessed
   require(attribute.sgpr_base+1<info.user_data.size(),"fetch descriptor UD pair");
   u64 base=0;memcpy(&base,info.user_data.data()+attribute.sgpr_base,8);
   const u64 address=(base&0xffffffffffffull)+u64(attribute.dword_offset)*4;
   constexpr u64 count=sizeof(AmdGpu::Buffer);require(address&&address<=T8::guest_size-count,"fetch descriptor arena");
   std::ifstream table(std::getenv("T985_RANGES"));u64 guest,size,offset;bool found=false;
   while(table>>guest>>size>>offset){
    if(address<guest||count>size||address-guest>size-count)continue;
    std::array<u8,count> bytes{};std::ifstream input(std::getenv("T985_CAPTURE"),std::ios::binary);
    const u64 file_offset=offset+address-guest;input.seekg(file_offset);input.read((char*)bytes.data(),count);require(u64(input.gcount())==count,"fetch descriptor corpus read");
    for(u64 i=0;i<count;++i)if(T8::Mapped(address+i,1))require(*T8::GuestToHost(address+i,1)==bytes[i],"corpus descriptor conflicts with prior witness");
    memcpy(T8::GuestToHost(address,count),bytes.data(),count);T8::mapped.push_back({address,address+count});
    std::cerr<<"fetch descriptor semantic="<<unsigned(attribute.semantic)<<" ud="<<unsigned(attribute.sgpr_base)<<" dw="<<unsigned(attribute.dword_offset)<<" guest="<<std::hex<<address<<" file_offset="<<file_offset<<" words=";
    for(size_t i=0;i<count;i+=4){u32 word;memcpy(&word,bytes.data()+i,4);std::cerr<<word<<",";}std::cerr<<std::dec<<std::endl;
    found=true;break;
   }require(found,"fetch descriptor absent from preserved corpus");
  }
 }
 auto spv=Shader::Backend::SPIRV::EmitSPIRV(target,runtime,ir,binding);
 Shader::StageSpecialization regenerated(info,runtime,target,spec.start);
 require(regenerated.runtime_info==spec.runtime_info&&regenerated.start==spec.start,"runtime/binding changed");
 std::cerr<<"specialization diagnostics: buffers "<<regenerated.buffers.size()<<"/"<<spec.buffers.size()<<" images "<<regenerated.images.size()<<"/"<<spec.images.size()<<" samplers "<<regenerated.samplers.size()<<"/"<<spec.samplers.size()<<" fetch_equal "<<(regenerated.fetch_shader_data==spec.fetch_shader_data)<<" vs_attribs_equal "<<(regenerated.vs_attribs==spec.vs_attribs)<<" bitset_equal "<<(regenerated.bitset==spec.bitset)<<std::endl;
 require(regenerated.buffers.size()==spec.buffers.size()&&regenerated.images.size()==spec.images.size()&&regenerated.samplers.size()==spec.samplers.size()&&regenerated==spec&&spec==regenerated,"specialization mismatch");
 Serialization::Archive generated_meta;Serialization::Writer mw{generated_meta};mw.Write(mv);mw.Write(bv);mw.Write(ph);mw.Write(idx);regenerated.Serialize(generated_meta);
 if(!info.samplers.empty())CheckCanonicalization(info);
 auto canonical=CanonicalInfo(info); Serialization::Archive canonical_ar{std::move(canonical)};generated_meta.Merge(canonical_ar);

 std::filesystem::path generation=argv[4];require(!std::filesystem::exists(generation),"fresh generation required");std::filesystem::create_directory(generation);
 auto write=[&](const std::string& name,const void* ptr,size_t size){require(T8::Cache::Write(generation/name,ptr,size),"native Write failed");};
 char metaname[64],spvname[64],keyname[64];snprintf(metaname,sizeof(metaname),"0x%016llx.meta",(unsigned long long)ph);snprintf(spvname,sizeof(spvname),"0x%016llx_%llu.spv",(unsigned long long)info.pgm_hash,(unsigned long long)idx);snprintf(keyname,sizeof(keyname),"c_0x%016llx.key",(unsigned long long)ph);
 auto mb=generated_meta.TakeOff();write("profile.bin",&target,sizeof(target));write(metaname,mb.data(),mb.size());write(spvname,spv.data(),spv.size()*4);
 std::cout<<"generated one native83 graphics stage; SPIRV words="<<spv.size()<<" SRT witnessed reads="<<witness.size()<<std::endl;
 return 0;
 }catch(const std::exception& e){std::cerr<<e.what()<<std::endl;return 1;}}
