#include <fstream>
#include <iostream>
#include "common/serdes.h"
#include "shader_recompiler/info.h"
#include "shader_recompiler/specialization.h"
#include "native_serializers.inc"
int main(int argc,char**argv){try{
 std::ifstream f(argv[1],std::ios::binary);std::vector<u8> data{std::istreambuf_iterator<char>(f),{}};Serialization::Archive ar{std::move(data)};Serialization::Reader rd{ar};auto base=ar.CurrPtr();
 auto at=[&](){return ar.CurrPtr()-base;};auto field=[&](const char* name,auto& obj){auto start=at();rd.Read(obj);std::cout<<name<<" "<<start<<" "<<at()<<"\n";};
 u32 v,b;u64 ph,idx;field("version",v);field("binary",b);field("permutation_hash",ph);field("index",idx);
 Shader::StageSpecialization spec{};field("spec.start",spec.start);field("spec.runtime_info",spec.runtime_info);std::string bits;field("spec.bitset",bits);u64 fetch;field("fetch_size",fetch);
 if(fetch){auto start=at();Shader::Gcn::FetchShaderData fd;fd.Deserialize(ar);std::cout<<"fetch_data "<<start<<" "<<at()<<"\n";}
 field("spec.vs_attribs",spec.vs_attribs);field("spec.buffers",spec.buffers);field("spec.images",spec.images);field("spec.fmasks",spec.fmasks);field("spec.samplers",spec.samplers);
 auto offset=at();Shader::Info info{};info.Deserialize(ar);
#define FIELD(x) std::cout<<"info." #x<<" "<<offset+offsetof(Shader::InfoPersistent,x)<<" "<<offset+offsetof(Shader::InfoPersistent,x)+sizeof(info.x)<<"\n";
 FIELD(buffers) FIELD(images) FIELD(samplers) FIELD(fmasks) FIELD(ud_mask) FIELD(fetch_shader_sgpr_base) FIELD(pgm_hash) FIELD(tess_consts_dword_offset) FIELD(tess_consts_ptr_base) FIELD(stage) FIELD(l_stage) FIELD(mrt_mask) FIELD(has_fetch_shader) FIELD(has_bitwise_xor) FIELD(uses_dma)
#undef FIELD
 std::cout<<"persistent "<<offset<<" "<<offset+sizeof(Shader::InfoPersistent)<<"\n";
 std::cout<<"tail_padding "<<offset+offsetof(Shader::InfoPersistent,uses_dma)+sizeof(info.uses_dma)<<" "<<offset+sizeof(Shader::InfoPersistent)<<"\n";auto flat=offset+sizeof(Shader::InfoPersistent);std::cout<<"flattened_ud_buf "<<flat<<" "<<flat+8+info.flattened_ud_buf.size()*4<<"\n";
 std::cout<<"srt "<<flat+8+info.flattened_ud_buf.size()*4<<" "<<at()<<"\n";
 for(auto name:{0,1,2,3}){
 auto dump=[&](const auto& list,const char* label){std::cout<<"layout."<<label<<" "<<sizeof(list)<<" "<<list.size()<<" "<<list.capacity()<<"\n";auto storage=reinterpret_cast<const u8*>(list.data())-reinterpret_cast<const u8*>(&info)+offset;std::cout<<"inactive."<<label<<" "<<storage+list.size()*sizeof(list[0])<<" "<<storage+list.capacity()*sizeof(list[0])<<"\n";for(size_t i=0;i<list.size();++i){auto q=reinterpret_cast<const u8*>(&list[i])-reinterpret_cast<const u8*>(&info)+offset;std::cout<<"active."<<label<<" "<<q<<" "<<q+sizeof(list[i])<<"\n";}};
 if(name==0)dump(info.buffers,"buffers");if(name==1)dump(info.images,"images");if(name==2)dump(info.samplers,"samplers");if(name==3)dump(info.fmasks,"fmasks");}
 if(argc>2){
 std::array<u32,16> ud{};Shader::ShaderParams params{.user_data=std::span<const u32,16>(ud)};alignas(Shader::Info) unsigned char sa[sizeof(Shader::Info)],sb[sizeof(Shader::Info)];memset(sa,0x55,sizeof(sa));memset(sb,0xaa,sizeof(sb));
 auto* a=std::construct_at(reinterpret_cast<Shader::Info*>(sa),info.stage,info.l_stage,params);
 auto* b=std::construct_at(reinterpret_cast<Shader::Info*>(sb),info.stage,info.l_stage,params);
 Serialization::Archive aa,bb;a->Serialize(aa);b->Serialize(bb);auto va=aa.TakeOff(),vb=bb.TakeOff();std::vector<bool> permitted(va.size());
 auto mark=[&](const auto& list){auto off=reinterpret_cast<const u8*>(list.data())-reinterpret_cast<const u8*>(a);for(size_t j=0;j<list.capacity()*sizeof(list[0]);++j)permitted.at(off+j)=true;};mark(a->buffers);mark(a->images);mark(a->samplers);mark(a->fmasks);
 for(size_t j=offsetof(Shader::InfoPersistent,uses_dma)+sizeof(a->uses_dma);j<sizeof(Shader::InfoPersistent);++j)permitted.at(j)=true;
 size_t differences=0;for(size_t j=0;j<va.size();++j)if(va[j]!=vb[j]){if(!permitted[j])throw std::runtime_error("poison escaped inactive storage/padding");++differences;}
 if(!differences)throw std::runtime_error("no poison witness");std::cout<<"POISON "<<differences<<" "<<va.size()<<"\n";std::destroy_at(a);std::destroy_at(b);
 }
 return 0;
 }catch(const std::exception&e){std::cerr<<e.what();return 1;}}
