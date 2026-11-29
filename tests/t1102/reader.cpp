#include <iostream>
#include "t235_shader_package.h"
extern "C" const char* lift_session_build(){return "690311ac446140b803cb826b8bdc3dd9";}
int main(int argc,char**argv){try{
 if(argc!=2)throw std::runtime_error("usage: reader package");
 std::filesystem::path dir=argv[1];std::vector<unsigned char> profile;
 if(!T8::Cache::Read(dir/"profile.bin",profile))throw std::runtime_error("profile");
 setenv("ME1_T8_SHADER_PACKAGE",dir.c_str(),1);T235::Open(profile.data(),profile.size());
 if(T235::package!=dir||T235::files.size()!=350)throw std::runtime_error("acceptance");
 for(const auto& name:T235::files){auto source=std::filesystem::path("/writable")/name;std::vector<unsigned char> data;
  if(T235::Select(source)!=dir/name||!T8::Cache::Read(T235::Select(source),data))throw std::runtime_error("select/read");}
 auto miss=std::filesystem::path("/writable/g_0xffffffffffffffff.key");if(T235::Select(miss)!=miss)throw std::runtime_error("fallback");
 std::cout<<"PASS 350 native files; effective89 Open/Select/Read; unknown fallback; GPU not tested\n";return 0;
 }catch(const std::exception&e){std::cerr<<e.what()<<std::endl;return 1;}}
