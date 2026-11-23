#include <sys/mman.h>
#include <cstdio>
#include "shader_recompiler/frontend/fetch_shader.h"
int main(){
 constexpr u64 addr=0x5aeec000, size=0x100000000;
 auto* arena=(unsigned char*)mmap(nullptr,size,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_ANONYMOUS|MAP_NORESERVE,-1,0);
 if(arena==MAP_FAILED)return 1;
 T8::guest_base=arena;T8::guest_size=size;T8::mapped={{addr,addr+4096}};
 u32 terminal=0xbe802000;memcpy(arena+addr,&terminal,4);
 std::array<u32,16> ud{};memcpy(ud.data(),&addr,8);Shader::Info info;info.user_data=ud;info.has_fetch_shader=true;
 if(Shader::Gcn::GetFetchShaderCode(info,0)!=(const u32*)(arena+addr))return 2;
 auto data=Shader::Gcn::ParseFetchShader(info);if(!data || data->size!=4)return 3;
 for(u64 invalid:{0ULL,0x5aeeb000ULL,0x5aeec001ULL,0x100000000ULL}){memcpy(ud.data(),&invalid,8);bool caught=false;try{Shader::Gcn::GetFetchShaderCode(info,0);}catch(const std::runtime_error&){caught=true;}if(!caught)return 4;}
 bool caught=false;try{Shader::Gcn::GetFetchShaderCode(info,15);}catch(const std::runtime_error&){caught=true;}if(!caught)return 5;
 puts("PASS actual GetFetchShaderCode + ParseFetchShader at guest_base + 0x5aeec000; invalid addresses/SGPR rejected");munmap(arena,size);
}
