#define VK_NO_PROTOTYPES
#include "t8_fps_hud.h"
#include <cassert>
#include <vector>
extern "C" int t8_diag_get_breakdown(T8DiagBreakdown*b){*b={};return 0;}
int main(){using namespace T8::FpsHud;for(unsigned h:{720u,1080u}){unsigned w=h*16/9;HudRect rect{0,0,w*28/100,h,h>=1000?2u:1u,true};std::vector<uint8_t> p(size_t(rect.w)*h*4);RasterizeBanner(p.data(),rect,"Menu rapido\nFPS 60\n> Monitor\n  Energia",false,true);auto pixel=[&](unsigned x,unsigned y,unsigned c){return p[(size_t(y)*rect.w+x)*4+c];};assert(pixel(0,0,0)==22&&pixel(rect.w-1,0,0)==45);unsigned y=kPadY+2*(kGlyphH+2)*rect.scale;assert(pixel(2,y,0)==59&&pixel(10,y,0)==37);assert(pixel(5,h-36,0)==36);}return 0;}
