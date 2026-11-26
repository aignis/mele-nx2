// SPDX-License-Identifier: GPL-3.0-or-later
// f952 offline translation and native variant reader; no Vulkan calls.
#include <filesystem>
#include <fstream>
#include <sstream>
#include <sys/mman.h>
#include <fcntl.h>
#include <unistd.h>
#include "t245_request.h"
#include "common/hash.h"
#include "shader_recompiler/recompiler.h"
#include "shader_recompiler/backend/spirv/emit_spirv.h"
#include "shader_recompiler/specialization.h"
#include "common/serdes.h"
#include "t245_shader_variant.h"
#include "t245_native_serialization.inc"
static void require(bool yes,const char* why){if(!yes)throw std::runtime_error(why);}
static std::vector<u8> raw(const std::filesystem::path& p){std::ifstream f(p,std::ios::binary);require(bool(f),"open input");return {std::istreambuf_iterator<char>(f),{}};}
struct Input {
 T241::Request header;Shader::RuntimeInfo runtime{};Shader::Backend::Bindings start;
 std::vector<u8> bytes;std::array<u32,16> ud;std::vector<u32> code;
 explicit Input(const std::filesystem::path& root) {
  bytes=raw(root/"request.bin");require(bytes.size()>=sizeof(header),"request header");size_t off=0;
  const auto read=[&](void* p,size_t n){require(n<=bytes.size()-off,"request bounds");std::memcpy(p,bytes.data()+off,n);off+=n;};
  read(&header,sizeof(header));require(!std::memcmp(header.magic,"T241REQ1",8),"request magic");
  require(header.runtime_size==sizeof(runtime) && header.profile_size==sizeof(Shader::Profile) && header.binding_size==sizeof(start) && header.user_words==16,"request ABI");
  require(header.stage<=6 && header.logical<Shader::MaxStageTypes && header.code_words && header.code_words<1000000,"request stage/code");
  read(&start,sizeof(start));read(&runtime,sizeof(runtime));off+=header.profile_size;require(off<=bytes.size(),"profile bounds");read(ud.data(),sizeof(ud));code.resize(header.code_words);read(code.data(),code.size()*4);require(off==bytes.size(),"request trailing bytes");
  struct Range {u64 address,size,prefix;std::string file;};std::vector<Range> ranges;std::ifstream index(root/"memory.tsv");Range v{};u64 limit=0;
  while(index>>v.address>>v.size>>v.prefix>>v.file){require(v.prefix==(v.address&4095) && v.size && v.address+v.size>=v.address,"range bounds");limit=std::max(limit,v.address+v.size);ranges.push_back(v);}
  require(!ranges.empty() && limit<=0x100000000ULL,"capture arena bounds");limit=(limit+4095)&~4095ULL;
  T8::guest_base=static_cast<unsigned char*>(mmap(nullptr,limit,PROT_NONE,MAP_PRIVATE|MAP_ANONYMOUS|MAP_NORESERVE,-1,0));require(T8::guest_base!=MAP_FAILED,"reserve capture arena");T8::guest_size=limit;T8::mapped.clear();
  for(const auto& r:ranges) {
   require(r.file.find('/')==std::string::npos && r.file.find("..") == std::string::npos,"range filename");int fd=open((root/r.file).c_str(),O_RDONLY);require(fd>=0,"open captured memory");require(std::filesystem::file_size(root/r.file)==r.size+r.prefix,"range file size");
   auto* at=T8::guest_base+r.address-r.prefix;const auto n=(r.prefix+r.size+4095)&~4095ULL;auto* p=mmap(at,n,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_FIXED,fd,0);close(fd);require(p==at,"map captured memory");T8::mapped.push_back({r.address,r.address+r.size});
  }
  require(T8::Mapped(header.base,code.size()*4),"shader code not captured");require(!std::memcmp(T8::GuestToHost(header.base,code.size()*4),code.data(),code.size()*4),"live shader bytes differ");
 }
 Shader::Info fresh()const {
  auto span=std::span<const u32>(reinterpret_cast<const u32*>(T8::GuestToHost(header.base,code.size()*4)),code.size());
  Shader::ShaderParams params{std::span<const u32,16>(ud),span,header.hash};return {Shader::Stage(header.stage),Shader::LogicalStage(header.logical),params};
 }
 ~Input(){if(T8::guest_base && T8::guest_base!=MAP_FAILED)munmap(T8::guest_base,T8::guest_size);T8::guest_base=nullptr;}
};
static unsigned translations=0;
static std::vector<u32> compile(const Input& in,const Shader::Profile& profile,Shader::Info& info,Shader::RuntimeInfo& runtime,Shader::Backend::Bindings& bindings) {
 ++translations;Shader::Pools pools;auto ir=Shader::TranslateProgram(in.code,pools,info,runtime,profile);return Shader::Backend::SPIRV::EmitSPIRV(profile,runtime,ir,bindings);
}
static void save(const std::filesystem::path& file,const void* ptr,size_t size){require(T8::Cache::Write(file,ptr,size),"write native blob");}
static void index_package(const std::filesystem::path& dir) {
 std::vector<std::filesystem::path> files;for(const auto& e:std::filesystem::directory_iterator(dir))if(e.path().extension()==".bin" || e.path().extension()==".meta" || e.path().extension()==".spv")files.push_back(e.path());std::sort(files.begin(),files.end());
 std::ofstream index(dir/"native.tsv");index<<"ME1_F952_NATIVE_V1\n"<<T8_CACHE_ID<<'\n';
 for(auto p:files){auto bytes=raw(p);auto hash=XXH3_128bits(bytes.data(),bytes.size());char hex[33];std::snprintf(hex,sizeof(hex),"%016llx%016llx",(unsigned long long)hash.high64,(unsigned long long)hash.low64);index<<p.filename().string()<<'\t'<<bytes.size()<<'\t'<<hex<<'\n';}
 require(bool(index),"write package index");
}
int main(int argc,char** argv) {
 try {
  require(argc==5,"usage: arm-export export|consume|incompatible PROFILE INPUT_DIRECTORY PACKAGE_DIRECTORY");
  std::vector<u8> profile_bytes;require(T8::Cache::Read(argv[2],profile_bytes) && profile_bytes.size()==sizeof(Shader::Profile),"profile identity/size");Shader::Profile profile{};std::memcpy(&profile,profile_bytes.data(),sizeof(profile));
  const std::string mode=argv[1];const std::filesystem::path dir=argv[4];
  if(mode=="incompatible") {
   std::filesystem::copy(argv[3],dir,std::filesystem::copy_options::recursive);std::vector<u8> guard;require(T8::Cache::Read(dir/"variant.bin",guard) && guard.size()>=T245::GuardBindingsOffset+12,"read variant guard");u32 before{};std::memcpy(&before,guard.data()+T245::GuardBindingsOffset,4);++before;std::memcpy(guard.data()+T245::GuardBindingsOffset,&before,4);save(dir/"variant.bin",guard.data(),guard.size());index_package(dir);return 0;
  }
  Input in(argv[3]);auto info=in.fresh();auto runtime=in.runtime;auto bindings=in.start;
  const u64 permutation_hash=HashCombine(in.header.hash,in.header.permutation);const auto meta_name=T245::Hex(permutation_hash)+".meta";const auto spv_name=T245::Hex(in.header.hash)+"_"+std::to_string(in.header.permutation)+".spv";
  const auto variant_guard=T245::Guard(info,runtime,in.code,in.header.permutation,bindings);
  std::vector<u32> spv;bool hit=false;std::string reason="absent";
  if(mode=="consume") {
   require(setenv("ME1_T8_SHADER_PACKAGE",dir.c_str(),1)==0,"set explicit package test path");
   T235::Open(&profile,sizeof(profile)); // T235 package selection is set by the launcher, not inferred from game identity.
   hit=T245::TryLoad(info,runtime,profile,in.code,in.header.permutation,bindings,spv,&reason);
   if(!hit)spv=compile(in,profile,info,runtime,bindings);
   auto output=dir;output+=".consumed.spv";std::ofstream f(output,std::ios::binary);f.write(reinterpret_cast<const char*>(spv.data()),spv.size()*4);require(bool(f),"write consumed SPIRV");
  }else {
   require(mode=="export","unknown mode");require(std::filesystem::create_directory(dir),"output must be new");spv=compile(in,profile,info,runtime,bindings);Shader::StageSpecialization spec(info,runtime,profile,in.start);
   auto blob=T245::Meta(info,spec,permutation_hash,size_t(in.header.permutation));save(dir/meta_name,blob.data(),blob.size());save(dir/spv_name,spv.data(),spv.size()*4);save(dir/"profile.bin",&profile,sizeof(profile));save(dir/"variant.bin",variant_guard.data(),variant_guard.size());index_package(dir);
  }
  std::printf("T245_OFFLINE mode=%s stage=%u logical=%u hash=%llx start=%u,%u,%u final=%u,%u,%u hit=%u translations=%u reject=%s spv_words=%zu\n",mode.c_str(),in.header.stage,in.header.logical,(unsigned long long)in.header.hash,in.start.unified,in.start.buffer,in.start.user_data,bindings.unified,bindings.buffer,bindings.user_data,unsigned(hit),translations,reason.c_str(),spv.size());return 0;
 }catch(const std::exception& e){std::fprintf(stderr,"T245_OFFLINE FAIL %s\n",e.what());return 1;}
}
