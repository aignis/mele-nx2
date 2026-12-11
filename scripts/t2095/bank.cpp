// Differential bank for the effective Switch parser; no emulator or game data required.
#include <cassert>
#include <cstdio>
#include "common/serdes.h"
#include "shader_recompiler/frontend/fetch_shader.h"
#include "shader_recompiler/frontend/instruction.h"
namespace Shader::Gcn { std::optional<FetchShaderData> BaselineFetch(const Shader::Info&); }
using namespace Shader::Gcn;
static u32 enc(InstEncoding e) { return u32(e); }
static std::vector<u32> fixture(unsigned n, bool typed, unsigned instance, unsigned offset) {
 std::vector<u32> v={enc(InstEncoding::SMRD)|(2<<22)|(8<<15)|(1<<9)|0x100|4,
 enc(InstEncoding::VOP2)|(37u<<25)|5,
 enc(InstEncoding::VOP2)|(37u<<25)|(3<<17)|(3<<9)|6};
 for(unsigned i=0;i<n;++i){
  v.push_back(typed ? enc(InstEncoding::MTBUF)|((i%4)<<16)|(4<<19)|(7<<23)|offset : enc(InstEncoding::MUBUF)|((i%4)<<18)|offset);
  v.push_back((2<<16)|((4+i*4)<<8)|instance);
 }
 v.push_back(enc(InstEncoding::VOP1)|(1<<9)|242);
 v.push_back(enc(InstEncoding::SOPP)|(12<<16));
 v.push_back(0xbe802000);return v;
}
int main(){
 std::vector<u32> arena(4096);T8::guest_base=(unsigned char*)arena.data();T8::guest_size=arena.size()*4;
 u64 address=64;std::array<u32,16> ud{};memcpy(ud.data(),&address,8);
 Shader::Info info;info.user_data=ud;info.has_fetch_shader=true;
 auto load=[&](const std::vector<u32>& v){memcpy((char*)arena.data()+address,v.data(),v.size()*4);T8::mapped={{address,address+v.size()*4}};};
 unsigned cases=0;
 for(bool typed:{false,true})for(unsigned n:{1,4,9,16})for(unsigned instance=0;instance<4;++instance)for(unsigned offset:{0,1,127,255,256,4095}){
  auto v=fixture(n,typed,instance,offset);load(v);auto a=ParseFetchShader(info),b=BaselineFetch(info);assert(a&&b&&*a==*b&&a->size==b->size);
  assert(a->attributes.size()==n&&a->vertex_offset_sgpr==5&&a->instance_offset_sgpr==6);
  for(unsigned i=0;i<n;++i){auto& x=a->attributes[i];assert(x.semantic==i&&x.dest_vgpr==4+i*4&&x.num_elements==i%4+1&&x.sgpr_base==2&&x.dword_offset==4&&x.instance_data==instance&&x.inst_offset==u8(offset));assert(x.data_format==(typed?4:0)&&x.num_format==(typed?7:0));}
  Serialization::Archive ar;a->Serialize(ar);ar.TakeOff(); // TakeOff resets cursor, preserves storage until moved.
  FetchShaderData copy=*a;assert(copy.Deserialize(ar));assert(copy==*a&&copy.size==a->size);
  auto bytes=ar.TakeOff();assert(bytes.size()>10);bytes.resize(7);Serialization::Archive bad(std::move(bytes));auto prior=copy;assert(!copy.Deserialize(bad)&&copy==prior);
  ++cases;
 }
 auto good=fixture(1,false,0,0);
 for(size_t n=0;n<good.size();++n){auto v=good;v.resize(n);load(v);assert(!ParseFetchShader(info));}
 for(auto v:std::vector<std::vector<u32>>{{0xffffffff,0xbe802000},{enc(InstEncoding::MUBUF),0,0xbe802000},{enc(InstEncoding::SMRD)|(127<<15)|0x100,0xbe802000},{enc(InstEncoding::VOP1)|(1<<9)|255,0xbe802000}}){load(v);assert(!ParseFetchShader(info));}
 for(u64 invalid:{0ULL,65ULL,16384ULL}){memcpy(ud.data(),&invalid,8);assert(!ParseFetchShader(info));}memcpy(ud.data(),&address,8);
 info.fetch_shader_sgpr_base=15;assert(!ParseFetchShader(info));info.fetch_shader_sgpr_base=0;info.has_fetch_shader=false;assert(!ParseFetchShader(info));
 auto a=FetchShaderData{},b=a;a.attributes.emplace_back();b.attributes.emplace_back();assert(a==b);
 b.attributes[0].inst_offset=1;assert(!(a==b));b=a;b.attributes[0].data_format=1;assert(!(a==b));b=a;b.attributes[0].num_format=1;assert(!(a==b));
 printf("PASS %u differential fixtures + invalid/truncated + serialization reuse/failure + full attribute equality\n",cases);
}
