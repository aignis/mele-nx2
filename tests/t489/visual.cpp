#include "t8_fps_hud.h"
#include <cassert>
#include <vector>
extern "C" unsigned lift_overlay_revision(){return 1;}
extern "C" unsigned lift_overlay_is_open(){return 1;}
extern "C" void lift_overlay_get_hud_lines(char* s,size_t n){std::snprintf(s,n,"FPS 60 MS 16.7 GPU 1007 RC 0\nPOR DEFECTO");}
extern "C" int t8_diag_get_breakdown(T8DiagBreakdown*b){*b={};return 0;}
int main(){using namespace T8::FpsHud; State s;std::vector<uint8_t> p(kStagingBytes);s.UpdateAndRasterize(1,{1280,720},VK_FORMAT_R8G8B8A8_UNORM,p.data());assert(!std::strstr(s.text,"gpu_ms"));assert(!std::strstr(s.text,"clk_gpu_mhz"));assert(!std::strstr(s.text,"APM rc"));const char* row="  SHADERS: M1 L1 (REINICIO)";for(unsigned h:{720u,1080u}){unsigned scale=h>=1000?2:1;assert(std::strlen(row)*(kGlyphW+1)*scale+2*kPadX <= (h*16/9)*28/100);}}
