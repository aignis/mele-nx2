// Development f5 mode policy; the archived F22 candidate keeps its historical marker.
#define main native_producer_main
#include "produce_shader_package.cpp"
#undef main
#include <sys/stat.h>
int main() {
 fsdevMountSdmc();freopen("sdmc:/paths.txt","w",stdout);setvbuf(stdout,nullptr,_IONBF,0);
 try {
  mkdir("sdmc:/me1",0777);mkdir("sdmc:/me1/f22",0777);
  const char* global="sdmc:/me1/shaders.strict";const char* scoped="sdmc:/me1/f22/shaders.strict";const char* mode="sdmc:/me1/shader-mode.txt";
  auto write=[](const char* p,const char* value){std::ofstream f(p);f<<value;f.close();if(!f)throw std::runtime_error("mode/marker write");};
  std::remove(mode);std::remove(scoped);write(global,"");
  ShaderPackage a;a.init();if(a.no_compile||a.entries.empty()||a.input!="sdmc:/me1/shaders.me1spk")throw std::runtime_error("global leaked or package not loaded");
  printf("PATH_PASS global_only strict=0 entries=%zu\n",a.entries.size());
  write(scoped,"");std::remove(global);ShaderPackage b;b.init();if(b.no_compile)throw std::runtime_error("F22 marker leaked into development mode");
  printf("PATH_PASS f22_only strict=0\n");
  write(global,"");write(mode,"strict");ShaderPackage c;c.init();if(!c.no_compile)throw std::runtime_error("strict mode absent");
  std::ifstream idx("sdmc:/requests.txt");std::string name;std::getline(idx,name);Request request("sdmc:/requests/"+name);gcn_profile profile{};gcn_runtime_info runtime{};auto d=request.desc(profile,runtime);gcn_shader* shader=nullptr;char err[2048]{};
  if(c.resolve(&d,&shader,err,sizeof err)!=GCN_OK)throw std::runtime_error(err);request.check(shader,d);gcn_shader_destroy(shader);
  if(c.compiles||c.hits!=1)throw std::runtime_error("strict translated");
  printf("PATH_PASS mode_strict old_markers_present=1 hits=1 compiles=0\n");
  std::remove(global);std::remove(scoped);ShaderPackage e;e.init();if(!e.no_compile)throw std::runtime_error("strict depends on old markers");
  printf("PATH_PASS mode_strict old_markers_absent=1\n");
  write(mode,"normal");write(global,"");write(scoped,"");ShaderPackage f;f.init();if(f.no_compile)throw std::runtime_error("normal mode overridden");
  printf("PATH_PASS mode_normal old_markers_present=1 strict=0\n");
  std::remove(mode);ShaderPackage g;g.init();if(g.no_compile)throw std::runtime_error("default not normal");
  printf("PATH_PASS default_normal strict=0\n");
  write(mode,"strict");if(std::rename("sdmc:/me1/shaders.me1spk","sdmc:/me1/held.me1spk"))throw std::runtime_error("rename");bool rejected=false;
  try{ShaderPackage h;h.init();}catch(const ShaderPackageError&){rejected=true;}
  if(!rejected)throw std::runtime_error("strict missing allowed");
  printf("PATH_PASS strict_missing_package rejected=1\n");
  write(mode,"normal");ShaderPackage normal;
  if(normal.resolve(&d,&shader,err,sizeof err)!=GCN_OK)throw std::runtime_error(err);request.check(shader,d);gcn_shader_destroy(shader);
  if(normal.no_compile||normal.compiles!=1)throw std::runtime_error("normal missing did not translate");
  std::rename("sdmc:/me1/held.me1spk","sdmc:/me1/shaders.me1spk");
  printf("PATH_PASS normal_missing_package fallback_compiles=1\n");
  write(mode,"invalid");rejected=false;try{ShaderPackage invalid;invalid.init();}catch(const ShaderPackageError&){rejected=true;}
  if(!rejected)throw std::runtime_error("invalid mode accepted");std::remove(mode);
  printf("PATH_PASS invalid_mode rejected=1\nPATHS_PASS mode_policy_and_native_load console_graphics_pending\n");return 0;
 }catch(const std::exception& e){printf("PATHS_FAIL %s\n",e.what());return 1;}
}
