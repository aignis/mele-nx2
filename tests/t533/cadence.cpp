#include "t8_fps_hud.h"
#include <cassert>
#include <vector>
static unsigned period=1000,rev=1,reads=0;
extern "C" unsigned lift_overlay_refresh_ms(){return period;}
extern "C" unsigned lift_overlay_revision(){return rev;}
extern "C" void lift_overlay_get_hud_lines(char*s,size_t n){snprintf(s,n,"FPS");}
extern "C" int t8_diag_get_breakdown(T8DiagBreakdown*b){++reads;*b={};return 0;}
int main(){for(auto ms:{500u,1000u,2000u}){period=ms;reads=0;T8::FpsHud::State s;std::vector<uint8_t> p(T8::FpsHud::kStagingBytes);auto frame=[&](uint64_t t){s.UpdateAndRasterize(t,{1280,720},VK_FORMAT_R8G8B8A8_UNORM,p.data());};frame(1);assert(reads==1);frame(uint64_t(ms)*1000000);assert(!s.rasterized&&reads==1);++rev;frame(uint64_t(ms)*1000000);assert(s.rasterized&&reads==1);frame(uint64_t(ms)*1000000+1);assert(s.rasterized&&reads==2);}}
