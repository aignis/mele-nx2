#include <cassert>
#include <cstring>
#include <fstream>
#include <iterator>
#include "common/serdes.h"
#include "shader_recompiler/ir/passes/srt.h"
#include "t235_srt_format.h"
namespace Shader {
#include "t235_srt_serialization.inc"
}
using Shader::PersistentSrtInfo;
static std::vector<u8> Encode(const PersistentSrtInfo& v){Serialization::Archive a;v.Serialize(a);return a.TakeOff();}
static void Rejected(std::vector<u8> bytes){
 PersistentSrtInfo v;v.program={0};v.walker_func=reinterpret_cast<Shader::PFN_SrtWalker>(0x1234);v.walker_func_size=7;
 Serialization::Archive a{std::move(bytes)};auto before=a.RemainingBytes();assert(!v.Deserialize(a));
 assert(v.program==std::vector<u32>{0} && v.flattened_bufsize_dw==16 && v.walker_func_size==7 && reinterpret_cast<uintptr_t>(v.walker_func)==0x1234);assert(a.RemainingBytes()==before);
}
int main(int argc,char** argv){
 PersistentSrtInfo v;v.flattened_bufsize_dw=17;v.program={1,0,3,1,16,4,0};
 if(argc==3 && std::string(argv[1])=="write"){
  auto data=Encode(v);std::ofstream f(argv[2],std::ios::binary);f.write(reinterpret_cast<char*>(data.data()),data.size());return !f;
 }
 if(argc==3 && std::string(argv[1])=="read"){
  std::ifstream f(argv[2],std::ios::binary);std::vector<u8> b{std::istreambuf_iterator<char>(f),{}};Serialization::Archive a{std::move(b)};PersistentSrtInfo loaded;assert(loaded.Deserialize(a));assert(loaded.program==v.program && loaded.flattened_bufsize_dw==17 && !loaded.walker_func && !loaded.walker_func_size);puts("PC_TO_PC_PASS");return 0;
 }
 auto good=Encode(v);assert(good.size()==16+4*v.program.size());
 for(size_t n=0;n<good.size();++n)Rejected(std::vector<u8>(good.begin(),good.begin()+n));
 Rejected(std::vector<u8>(48,0xaa)); // old raw PersistentSrtInfo must not create a vector
 auto change=[&](size_t off,u32 value){auto b=good;for(unsigned j=0;j<4;++j)b[off+j]=u8(value>>(8*j));Rejected(b);};
 change(4,0);change(8,15);change(8,1048577);change(12,0xffffffff);change(12,0);change(16,99);change(20,15);change(32,17);change(40,1);
 for(auto words:std::vector<std::vector<u32>>{{1,0,4},{1,0,0},{4,0},{2,1,0},{3,0,16,0},{0,0},{1,0,3,0,15,4,0},{1,0,3,0xffffffff,16,4,0}}){auto b=good;b.resize(16);b[12]=u8(words.size());b[13]=b[14]=b[15]=0;for(auto word:words)Shader::SrtWire::Append32(b,word);Rejected(b);}
 std::vector<u32> deep;for(int i=0;i<65;++i){deep.push_back(i?2:1);deep.push_back(0);}for(int i=0;i<65;++i)deep.push_back(4);deep.push_back(0);assert(!Shader::SrtWire::Valid(17,deep));
 PersistentSrtInfo empty;auto b=Encode(empty);Serialization::Archive a{std::move(b)};assert(empty.Deserialize(a));assert(empty.program==std::vector<u32>{0});
 puts("SRT_NEGATIVE_PASS old_raw all_truncations lengths versions operands depth End transactional");
}
