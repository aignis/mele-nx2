#include "t235_shader_package.h"
#include <cassert>
extern "C" const char* lift_session_build(){return "bf9c18d44d1ea0764d7712ab34a10a88";}
int main(int argc,char**argv){
 assert(argc==4);std::vector<unsigned char> profile;assert(T8::Cache::Read(argv[1],profile));
 if(std::string(argv[3])=="wrong-profile")profile[0]^=1;
 setenv("ME1_T8_SHADER_PACKAGE",argv[2],1);T235::Open(profile.data(),profile.size());
 bool hit=std::string(argv[3])=="hit";assert(hit==!T235::package.empty());
 std::filesystem::path known="/writable/c_0x00000055a4f90d19.key",unknown="/writable/c_0x0000000000000001.key";
 assert(T235::Select(unknown)==unknown);assert((T235::Select(known)!=known)==hit);
 return 0;
}
