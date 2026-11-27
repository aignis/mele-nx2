#include "t8_fps_hud.h"
#include "t8_overlay_bridge.inc"
#include <cassert>
#include <vector>
#include <cstring>
unsigned rev=0, mode=0, dumped=0; const char* lines=""; unsigned opts[4]{};
extern "C" void lift_overlay_get_hud_lines(char*d,size_t n){snprintf(d,n,"%s",lines);}
extern "C" unsigned lift_overlay_is_open(){return mode==0;}
extern "C" unsigned lift_overlay_hud_mode(){return mode;}
extern "C" unsigned lift_overlay_revision(){return rev;}
extern "C" uint32_t t8_diag_get(uint32_t i){return opts[i];}
extern "C" int t8_diag_set(uint32_t i,uint32_t v){opts[i]=v;return 0;}
extern "C" T8DiagShaderOptions t8_diag_shader_options(){return {1,1,1};}
extern "C" int t8_diag_dump_snapshot(){++dumped;return 0;}
extern "C" int t8_diag_get_breakdown(T8DiagBreakdown*b){*b={};b->shaders_compiling=2;return 0;}
int main(){using namespace T8::FpsHud; State s;std::vector<uint8_t> p(kStagingBytes);
auto frame=[&](uint64_t n){return s.UpdateAndRasterize(n,{1280,720},VK_FORMAT_R8G8B8A8_UNORM,p.data());};
assert(!frame(1));lines="FPS 60\nMENU 4\nEOP Deferred";++rev;assert(frame(2)&&s.rasterized);assert(strstr(s.text,"SHADERS (2)"));assert(strstr(s.text,"GpuDirty"));assert(s.cached_rect.h>33);assert(frame(3)&&!s.rasterized);
lines="";++rev;assert(!frame(4));lines="FPS 60";mode=1;++rev;assert(frame(5));assert(!strstr(s.text,"GpuDirty"));
mode=2;++rev;assert(frame(6)&&strstr(s.text,"GpuDirty"));
std::string many;for(int i=0;i<14;++i)many+=std::string(64,'A')+(i<13?"\n":"");lines=many.c_str();++rev;assert(frame(7));assert(s.cached_rect.h<=kMaxHudH);
assert(lift_overlay_diagnostic_count()==6);char b[128];for(unsigned i=0;i<6;++i){lift_overlay_diagnostic_line(i,b,sizeof b);assert(*b);}
for(unsigned i=0;i<4;++i){lift_overlay_diagnostic_action(i,1);assert(opts[i]==(i==T8_DIAG_HASH?T8_HASH_SAMPLED:1));lift_overlay_diagnostic_action(i,-1);assert(opts[i]==0);}
auto a=t8_diag_shader_options();lift_overlay_diagnostic_action(4,1);auto z=t8_diag_shader_options();assert(memcmp(&a,&z,sizeof a)==0);lift_overlay_diagnostic_action(5,1);assert(dumped==1);
puts("PASS multiline14x64 hidden revision six-items shaders-readonly");}
