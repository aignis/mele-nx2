#include "t8_fps_hud.h"
#include "lift_overlay.h"
#include <cassert>
#include <vector>
#include <fstream>
extern "C" void set_ui(unsigned,unsigned,unsigned);
extern "C" int t8_diag_get_breakdown(T8DiagBreakdown*b){*b={};return 0;}
int main(int argc,char**argv){using namespace T8::FpsHud;bool fixed=std::string(argv[1])=="candidate";
 for(auto extent:{VkExtent2D{1280,720},VkExtent2D{1920,1080}})for(unsigned cpu=0;cpu<2;++cpu)for(unsigned sub=0;sub<2;++sub){
 LiftOverlay ui;lift_overlay_init(&ui);ui.open=1;ui.submenu=sub;ui.config.cpu_metrics=cpu;
 unsigned count=sub?12:6;
 for(unsigned direction:{OVERLAY_DOWN,OVERLAY_UP})for(unsigned step=0;step<count+1;++step){
 set_ui(sub,ui.selected,cpu);State state;std::vector<uint8_t> pixels(kStagingBytes);assert(state.UpdateAndRasterize(1,extent,VK_FORMAT_R8G8B8A8_UNORM,pixels.data()));
 const char* selected=strstr(state.text,"\n> ");assert(selected);++selected;unsigned row=0;for(const char*p=state.text;p<selected;++p)if(*p=='\n')++row;
 if(fixed){assert(row<kMaxLines);unsigned line=row;const char*p=selected;
 do{const char*end=strchr(p,'\n');if(!end)end=p+strlen(p);assert(end-p<=40);unsigned width=kPadX+(end-p)*kGlyphAdvance*state.cached_rect.scale;assert(width<state.cached_rect.w);
 unsigned top=kPadY+line*(kGlyphH+2)*state.cached_rect.scale;assert(top+7*state.cached_rect.scale<state.cached_rect.h-36);
 bool glyph=false;for(unsigned y=top;y<top+7*state.cached_rect.scale;++y)for(unsigned x=kPadX;x<width;++x){auto off=(size_t(y)*state.cached_rect.w+x)*4;if(pixels[off]==245&&pixels[off+1]==247)glyph=true;}assert(glyph);
 p=*end?end+1:end;++line;
 }while(*p=='>');
 if(sub&&ui.selected==11){assert(strstr(selected,cpu?"ON":"OFF"));}
 }else if(sub&&ui.selected==11){assert(row>=kMaxLines);assert(strlen(state.text)<sizeof(state.text)-1);printf("REPRO selected=%u line=%u max=%u bytes=%zu buffer=%zu extent=%ux%u\n",ui.selected,row,kMaxLines,strlen(state.text),sizeof(state.text),extent.width,extent.height);}
 if(extent.width==1280&&cpu==0&&sub){std::ofstream f(std::string(argv[2])+"/"+argv[1]+"-row"+std::to_string(ui.selected)+".txt");f<<state.text;}
 unsigned expected=direction==OVERLAY_DOWN?(ui.selected+1)%count:(ui.selected+count-1)%count;
 lift_overlay_input(&ui,0,0);lift_overlay_input(&ui,direction,0);assert(ui.selected==expected);
 }
 }
 LiftOverlay toggle;lift_overlay_init(&toggle);toggle.open=1;toggle.submenu=1;toggle.selected=11;
 for(unsigned desired:{1u,0u}){lift_overlay_input(&toggle,0,0);lift_overlay_input(&toggle,OVERLAY_RIGHT,0);assert(toggle.config.cpu_metrics==desired);set_ui(1,11,toggle.config.cpu_metrics);char buf[1105];lift_overlay_get_hud_lines(buf,sizeof buf);assert(strstr(buf,desired?"ON":"OFF"));}
 puts(fixed?"PASS all selections, wrap, OFF/ON and rasterized state 720p/1080p":"PASS reference reproduces line cap, no byte or screen limit");}
