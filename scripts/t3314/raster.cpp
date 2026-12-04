#define VK_NO_PROTOTYPES
#include "t8_fps_hud.h"
#include <vector>
#include <fstream>
#include <sstream>
#include <cassert>
static std::string verdict;
extern "C" void lift_overlay_get_hud_lines(char*p,size_t n){snprintf(p,n,"%s",verdict.c_str());}
extern "C" unsigned lift_overlay_hud_mode(){return 1;}
extern "C" unsigned lift_overlay_is_open(){return 0;}
extern "C" unsigned lift_overlay_revision(){return 1;}
extern "C" int t8_diag_get_breakdown(T8DiagBreakdown*p){*p={};return 1;}
int main(int argc,char**argv){std::ifstream input(argv[1]);std::ostringstream s;s<<input.rdbuf();verdict=s.str();assert(!verdict.empty());T8::FpsHud::State hud;std::vector<uint8_t> pixels(T8::FpsHud::kStagingBytes);assert(hud.UpdateAndRasterize(1000000000,{1280,720},VK_FORMAT_R8G8B8A8_UNORM,pixels.data()));assert(strstr(hud.text,"PENDIENTE")||strstr(hud.text,"ERROR"));assert(!strstr(hud.text,"VALIDA"));auto r=hud.cached_rect;assert(r.w&&r.h);std::vector<unsigned char> frame(1280*720*3,35);for(unsigned y=0;y<r.h;++y)for(unsigned x=0;x<r.w;++x)for(unsigned c=0;c<3;++c)frame[((y+r.y)*1280+x+r.x)*3+c]=pixels[(y*r.w+x)*4+c];FILE*f=fopen(argv[2],"wb");assert(f);fprintf(f,"P6\n1280 720\n255\n");assert(fwrite(frame.data(),1,frame.size(),f)==frame.size());fclose(f);puts(hud.text);}
