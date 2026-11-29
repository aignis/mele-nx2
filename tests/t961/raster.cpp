#include "t961_progress.h"
#include "t8_fps_hud.h"
#include <cassert>
#include <vector>
#include <fstream>
int main(int argc,char** argv){
 assert(argc==2);using namespace T8::FpsHud;
 setenv("ME1_FPS_HUD","0",1);assert(!IsEnabledByEnv());
 const auto rect=ComputeRect({1280,720},48,6);assert(rect.valid);
 std::vector<uint8_t> pixels(size_t(rect.w)*rect.h*4+16,0xa5);
 T791::Progress p{45,45,43,1,1};char text[384];T961::Text(text,sizeof text,p,"complete");
 RasterizeBanner(pixels.data(),rect,text,false);
 size_t bright=0;for(size_t i=0;i<size_t(rect.w)*rect.h*4;i+=4)if(pixels[i+1]==255)++bright;
 assert(bright>100);
 for(size_t i=size_t(rect.w)*rect.h*4;i<pixels.size();++i)assert(pixels[i]==0xa5);
 std::ofstream out(argv[1],std::ios::binary);out<<"P6\n"<<rect.w<<" "<<rect.h<<"\n255\n";
 for(size_t i=0;i<size_t(rect.w)*rect.h*4;i+=4)out.write(reinterpret_cast<const char*>(pixels.data()+i),3);
}
