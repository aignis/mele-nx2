// Run with hosrun on an isolated SD containing the native package and requests.
#define main native_producer_main
#include "produce_shader_package.cpp"
#undef main
#include <sys/stat.h>
int main() {
 fsdevMountSdmc();freopen("sdmc:/paths.txt","w",stdout);setvbuf(stdout,nullptr,_IONBF,0);
 try {
  mkdir("sdmc:/me1",0777);mkdir("sdmc:/me1/f22",0777);
  auto marker=[](const char* p){std::ofstream f(p);if(!f)throw std::runtime_error("marker write");};
  const char* global="sdmc:/me1/shaders.strict";const char* scoped="sdmc:/me1/f22/shaders.strict";
  std::remove(scoped);marker(global);
  ShaderPackage a;a.init();if(a.no_compile||a.entries.size()!=112||a.input!="sdmc:/me1/shaders.me1spk")throw std::runtime_error("global leaked");
  printf("PATH_PASS global_only strict=0 entries=%zu input=%s\n",a.entries.size(),a.input.c_str());
  marker(scoped);std::remove(global);
  ShaderPackage b;b.init();if(!b.no_compile||b.entries.size()!=112)throw std::runtime_error("scoped absent");
  std::ifstream idx("sdmc:/requests.txt");std::string name;std::getline(idx,name);Request request(name);gcn_profile profile{};gcn_runtime_info runtime{};auto d=request.desc(profile,runtime);gcn_shader* shader=nullptr;char err[2048]{};
  if(b.resolve(&d,&shader,err,sizeof err)!=GCN_OK)throw std::runtime_error(err);request.check(shader,d);gcn_shader_destroy(shader);
  if(b.compiles||b.hits!=1)throw std::runtime_error("unexpected compile");
  printf("PATH_PASS scoped_only strict=1 entries=%zu hits=1 compiles=0\n",b.entries.size());
  marker(global);ShaderPackage c;c.init();if(!c.no_compile)throw std::runtime_error("both");printf("PATH_PASS both strict=1\n");
  std::remove(global);std::remove(scoped);ShaderPackage e;e.init();if(e.no_compile)throw std::runtime_error("neither");printf("PATH_PASS neither strict=0\n");
  marker(scoped);if(std::rename("sdmc:/me1/shaders.me1spk","sdmc:/me1/held.me1spk"))throw std::runtime_error("rename");bool rejected=false;
  try{ShaderPackage f;f.init();}catch(const ShaderPackageError&){rejected=true;}
  std::rename("sdmc:/me1/held.me1spk","sdmc:/me1/shaders.me1spk");if(!rejected)throw std::runtime_error("strict missing allowed");
  printf("PATH_PASS scoped_missing_package rejected=1\nPATHS_PASS boot_and_native_load only; console graphics pending\n");return 0;
 }catch(const std::exception& e){printf("PATHS_FAIL %s\n",e.what());return 1;}
}
