#include <sys/mman.h>
#include <fstream>
#include <iostream>
#include "common/serdes.h"
#include "shader_recompiler/info.h"
#include "shader_recompiler/specialization.h"
#include "shader_recompiler/frontend/fetch_shader.h"
#include "shader_recompiler/frontend/decode.h"
#include "shader_recompiler/recompiler.h"
#include "shader_recompiler/backend/spirv/emit_spirv.h"
#include "t8_cache_io.h"
#include "shader_serializers.inc"
#include "canonical_sampler.h"

#ifdef T985_DESTINATION89
#include "compiler_destination.h"
#else
#define T985_BUILD "bf9c18d44d1ea0764d7712ab34a10a88"
#endif
extern "C" const char* lift_session_build(){return T985_BUILD;}
void require(bool ok,const char* why){if(!ok)throw std::runtime_error(why);}
std::vector<u8> raw(const char* path){std::ifstream f(path,std::ios::binary);require(bool(f),"open input");return {std::istreambuf_iterator<char>(f),{}};}

static bool coherent_capture;
static std::string capture_memory,capture_ranges;
void CorpusRead(u64 address,u64 count,const char* kind){
 require(address&&count&&address<=T8::guest_size&&count<=T8::guest_size-address,"corpus arena range");
 std::ifstream table(coherent_capture ? capture_ranges.c_str() : std::getenv("T985_RANGES"));u64 guest,size,offset;bool found=false;
 while(table>>guest>>size>>offset){
  if(address<guest||count>size||address-guest>size-count)continue;
  std::vector<u8> bytes(count);std::ifstream input(coherent_capture ? capture_memory.c_str() : std::getenv("T985_CAPTURE"),std::ios::binary);
  const u64 file_offset=offset+address-guest;input.seekg(file_offset);input.read((char*)bytes.data(),count);require(u64(input.gcount())==count,"corpus read truncated");
  for(u64 i=0;i<count;++i)if(T8::Mapped(address+i,1))require(*T8::GuestToHost(address+i,1)==bytes[i],"corpus conflicts with SRT or prior witness");
  memcpy(T8::GuestToHost(address,count),bytes.data(),count);T8::mapped.push_back({address,address+count});
  std::cerr<<kind<<" guest="<<std::hex<<address<<" file_offset="<<file_offset<<" size="<<std::dec<<count;
  if(count==16){std::cerr<<" words="<<std::hex;for(size_t i=0;i<count;i+=4){u32 w;memcpy(&w,bytes.data()+i,4);std::cerr<<w<<",";}}
  std::cerr<<std::dec<<std::endl;found=true;break;
 }if(!found)std::cerr<<"MISSING kind="<<kind<<" address=0x"<<std::hex<<address<<" length="<<std::dec<<count<<std::endl;require(found,"required range absent from corpus");
}
void PrepareFetchInputs(std::span<const u32> code,Shader::Info& info){
 using namespace Shader;using namespace Shader::Gcn;
 GcnCodeSlice slice(code.data(),code.data()+code.size());GcnDecodeContext decoder;
 while(!slice.atEnd()){
  auto inst=decoder.decodeInstruction(slice);
  if(inst.opcode==Opcode::S_ENDPGM)break;
  if(inst.opcode!=Opcode::S_SWAPPC_B64)continue;
  require(info.stage==Stage::Vertex||info.stage==Stage::Export||info.stage==Stage::Local,"fetch stage");
  const u32 base=inst.src[0].code;require(base+1<info.user_data.size(),"fetch UD pair");
  u64 address=0;memcpy(&address,info.user_data.data()+base,8);require(address&&!(address&3),"fetch alignment");
  std::cerr<<"FETCH_POINTER stage="<<unsigned(info.stage)<<" sgpr="<<base<<" low=0x"<<std::hex<<info.user_data[base]<<" high=0x"<<info.user_data[base+1]<<" address=0x"<<address<<std::dec<<std::endl;
  // Decode the fetch instruction stream with the same decoder, importing each
  // instruction's maximum encoding before decoding; stop at its actual return.
  u64 cursor=address;
  while(true){
   // S_SETPC_B64 with a scalar-register source has no literal/SDWA/DPP
   // extension. Its captured four-byte return must not require a following word.
   CorpusRead(cursor,4,"fetch-code");
   const auto* ptr=reinterpret_cast<const u32*>(T8::GuestToHost(cursor,4));
   const u32 token=*ptr;
   const bool scalar_return=GetInstructionEncoding(token)==InstEncoding::SOP1 &&
       ((token>>8)&0xff)+u32(OpcodeMap::OP_MAP_SOP1)==u32(Opcode::S_SETPC_B64) &&
       (token&0xff)<104 && !(token&1);
   const u32 bytes=scalar_return?4:8;
   if(bytes==8)CorpusRead(cursor,bytes,"fetch-code");
   GcnCodeSlice one(ptr,ptr+bytes/4);auto sub=decoder.decodeInstruction(one);require(sub.length&&sub.length<=bytes,"fetch instruction length");
   cursor+=sub.length;require(cursor-address<=65536,"fetch return missing");
   if(sub.opcode==Opcode::S_SETPC_B64)break;
  }
  info.has_fetch_shader=true;info.fetch_shader_sgpr_base=base;
  auto fetch=ParseFetchShader(info);require(bool(fetch),"fetch parse");
  for(const auto& attr:fetch->attributes){
   if(attr.sgpr_base==IR::NumScalarRegs)continue;
   require(attr.sgpr_base+1<info.user_data.size(),"descriptor UD pair");u64 table=0;memcpy(&table,info.user_data.data()+attr.sgpr_base,8);
   std::cerr<<"fetch attribute semantic="<<unsigned(attr.semantic)<<" ud="<<unsigned(attr.sgpr_base)<<" dw="<<unsigned(attr.dword_offset)<<std::endl;
   CorpusRead((table&0xffffffffffffull)+u64(attr.dword_offset)*4,sizeof(AmdGpu::Buffer),"fetch-descriptor");
  }
 }
}

int main(int argc,char** argv){try {
#ifdef T985_DESTINATION89
 if(argc==2 && std::string(argv[1])=="--compiler-info"){std::cout<<T985_COMPILER_INFO<<std::endl;return 0;}
 require(argc==4 && (std::string(argv[1])=="--coherent-check" || std::string(argv[1])=="--coherent"),"destination89 requires closed coherent inputs");
#endif
 const bool load_only=argc==4 && std::string(argv[1])=="--coherent-check";
 coherent_capture=load_only || (argc==4 && std::string(argv[1])=="--coherent");
 require(coherent_capture || argc==5,"usage: produce-stage profile meta guest-code generation | --coherent prepared generation");
 std::filesystem::path prepared=coherent_capture?argv[2]:"";
 std::string profile_path=coherent_capture?(prepared/"profile.raw").string():argv[1];
 std::string meta_path=coherent_capture?(prepared/"meta478").string():argv[2];
 std::string code_path=coherent_capture?(prepared/"code.bin").string():argv[3];
 u64 captured_base=0;
 if(coherent_capture){
  require(!std::getenv("T985_CAPTURE")&&!std::getenv("T985_RANGES"),"external corpus prohibited for coherent capture");
  capture_memory=(prepared/"memory.bin").string();capture_ranges=(prepared/"ranges.tsv").string();
  std::ifstream base(prepared/"base.txt");require(bool(base>>captured_base),"capture base missing");
 }

 std::vector<u8> profile,meta,key;
 if(coherent_capture)profile=raw(profile_path.c_str());else require(T8::Cache::Read(profile_path,profile),"native83 Profile read");
 require(profile.size()==sizeof(Shader::Profile),"destination Profile size");
 if(coherent_capture)meta=raw(meta_path.c_str());else require(T8::Cache::Read(meta_path,meta),"native83 metadata");
 // Profile has 20 bytes of u32 fields followed by 38 bools and tail padding.
 // Validate raw bool encodings before constructing a C++ object.
 static_assert(sizeof(Shader::Profile)==60);
 for(size_t i=20;i<58;++i)require(profile[i]<=1,"incompatible Profile bool encoding");
 Shader::Profile target{};memcpy(&target,profile.data(),sizeof(target));
 Serialization::Archive ma{std::move(meta)};const auto* begin=ma.CurrPtr();Serialization::Reader mr{ma};
 u32 mv,bv;u64 ph,idx;mr.Read(mv);mr.Read(bv);mr.Read(ph);mr.Read(idx);
 require(mv==478&&bv==478,"native478 required");
 Shader::Info saved{};Shader::StageSpecialization spec{};spec.info=&saved;
 require(spec.Deserialize(ma)&&saved.Deserialize(ma),"native state decode");
 Serialization::Archive rebuilt;Serialization::Writer rw{rebuilt};rw.Write(mv);rw.Write(bv);rw.Write(ph);rw.Write(idx);spec.Serialize(rebuilt);saved.Serialize(rebuilt);
 const size_t used=ma.CurrPtr()-begin;const auto* end=rebuilt.CurrPtr();auto exact=rebuilt.TakeOff();auto original=ma.TakeOff();
 require(used==size_t(end-exact.data())&&exact==original,"exact writer478 reconstruction");
 if(!coherent_capture)require(saved.pgm_hash==797318503ull||saved.pgm_hash==4291212089ull,"unsupported program; supply a separate witnessed producer case");
 require(saved.flattened_ud_buf.size()>=16,"userdata missing");
 T8::guest_size=3584ull*1024*1024;T8::guest_base=(unsigned char*)mmap(nullptr,T8::guest_size,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_ANONYMOUS|MAP_NORESERVE,-1,0);
 require(T8::guest_base!=MAP_FAILED,"sparse guest state arena");
 std::vector<std::pair<u64,u32>> witness;
 if(coherent_capture){
  std::ifstream ranges(capture_ranges);u64 address,count,offset;
  while(ranges>>address>>count>>offset)CorpusRead(address,count,"coherent-return");
 }else{
 // Only direct UD-pointer SRTs have a complete read witness in the saved flat table.
 const auto& program=saved.srt_info.program;size_t pc=0;u64 cur=0;bool active=false;bool ended=false;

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
 }
 if(load_only){std::cout<<"PASS coherent input load only; no translation or GPU"<<std::endl;return 0;}
 auto bytes=raw(code_path.c_str());require(!bytes.empty()&&bytes.size()%4==0,"guest code size");std::vector<u32> code(bytes.size()/4);memcpy(code.data(),bytes.data(),bytes.size());
 // Native478 writes the entire persistent object, including unused inline capacity.
 // Clear backing storage before construction so those bytes cannot depend on host stack history.
 alignas(Shader::Info) unsigned char info_storage[sizeof(Shader::Info)]{};
 auto* info_ptr=std::construct_at(reinterpret_cast<Shader::Info*>(info_storage));
 struct InfoGuard {Shader::Info* p;~InfoGuard(){std::destroy_at(p);}} info_guard{info_ptr};
 auto& info=*info_ptr;info.stage=saved.stage;info.l_stage=saved.l_stage;info.pgm_hash=saved.pgm_hash;info.user_data=std::span(saved.flattened_ud_buf.data(),16);info.pgm_base=captured_base;
 auto runtime=spec.runtime_info;auto binding=spec.start;Shader::Pools pools;
 PrepareFetchInputs(code,info);
 auto ir=Shader::TranslateProgram(code,pools,info,runtime,target);
 require(info.srt_info.program==saved.srt_info.program&&info.flattened_ud_buf==saved.flattened_ud_buf,"regenerated state differs from complete SRT witness");
 auto spv=Shader::Backend::SPIRV::EmitSPIRV(target,runtime,ir,binding);
 Shader::StageSpecialization regenerated(info,runtime,target,spec.start);
 require(regenerated.runtime_info==spec.runtime_info&&regenerated.start==spec.start,"runtime/binding changed");
 std::cerr<<"specialization diagnostics: buffers "<<regenerated.buffers.size()<<"/"<<spec.buffers.size()<<" images "<<regenerated.images.size()<<"/"<<spec.images.size()<<" samplers "<<regenerated.samplers.size()<<"/"<<spec.samplers.size()<<" fetch_equal "<<(regenerated.fetch_shader_data==spec.fetch_shader_data)<<" vs_attribs_equal "<<(regenerated.vs_attribs==spec.vs_attribs)<<" bitset_equal "<<(regenerated.bitset==spec.bitset)<<std::endl;
 require(regenerated.buffers.size()==spec.buffers.size()&&regenerated.images.size()==spec.images.size()&&regenerated.samplers.size()==spec.samplers.size()&&regenerated==spec&&spec==regenerated,"specialization mismatch");
 Serialization::Archive generated_meta;Serialization::Writer mw{generated_meta};mw.Write(mv);mw.Write(bv);mw.Write(ph);mw.Write(idx);regenerated.Serialize(generated_meta);
 if(!info.samplers.empty())CheckCanonicalization(info);
 // Use the same archive for both serializers, as RegisterShaderMeta does.
 // Merge appends after allocated storage, not the writer cursor, and can insert
 // the specialization's reserved trailing byte ahead of Info.
 auto prefix=generated_meta;const auto* prefix_end=prefix.CurrPtr();auto prefix_bytes=prefix.TakeOff();
 const size_t info_offset=prefix_end-prefix_bytes.data();
 info.Serialize(generated_meta);

 std::filesystem::path generation=coherent_capture?argv[3]:argv[4];require(!std::filesystem::exists(generation),"fresh generation required");std::filesystem::create_directory(generation);
 auto write=[&](const std::string& name,const void* ptr,size_t size){require(T8::Cache::Write(generation/name,ptr,size),"native Write failed");};
 char metaname[64],spvname[64],keyname[64];snprintf(metaname,sizeof(metaname),"0x%016llx.meta",(unsigned long long)ph);snprintf(spvname,sizeof(spvname),"0x%016llx_%llu.spv",(unsigned long long)info.pgm_hash,(unsigned long long)idx);snprintf(keyname,sizeof(keyname),"c_0x%016llx.key",(unsigned long long)ph);
 auto mb=generated_meta.TakeOff();
 std::vector<u8> info_bytes(mb.begin()+info_offset,mb.end());CanonicalSamplers(info_bytes,info);
 std::copy(info_bytes.begin(),info_bytes.end(),mb.begin()+info_offset);
 write("profile.bin",&target,sizeof(target));write(metaname,mb.data(),mb.size());write(spvname,spv.data(),spv.size()*4);
 std::cout<<"generated one destination-bound graphics stage; SPIRV words="<<spv.size()<<" SRT witnessed reads="<<witness.size()<<std::endl;
 return 0;
 }catch(const std::exception& e){std::cerr<<e.what()<<std::endl;return 1;}}
