#include "t8_fps_hud.h"
#include "lift_overlay.h"
#include <cassert>
#include <fstream>
#include <vector>
extern "C" void fixture(unsigned,unsigned,unsigned,unsigned);
extern "C" void lift_overlay_diagnostic_line(unsigned i,char*d,size_t n){const char* v[]={"EOP Deferred","Control texturas Tracked","COMPUTE BaseAddr","GC Default","SHADERS: M0 L0 (REINICIO)","DUMP SNAPSHOT","","idle rechazos=0","EOS Native CS=123 PS=456 GDS=789","Espera GPU global Off efectivo=0"};snprintf(d,n,"%s",v[i]);}
static unsigned called=99;
extern "C" void lift_overlay_diagnostic_action(unsigned i,int){called=i;}
int main(){
for(unsigned sub=0;sub<2;sub++) {LiftOverlay ui;lift_overlay_init(&ui);ui.open=1;ui.submenu=sub;unsigned visited=0;for(unsigned k=0;k<(sub?11:6);k++){unsigned id,nav;assert(lift_overlay_menu_row(sub,k,&id,&nav));visited|=1u<<ui.selected;lift_overlay_input(&ui,OVERLAY_DOWN,k*2);lift_overlay_input(&ui,0,k*2+1);}assert(ui.selected==0);assert(!sub||!(visited&(1u<<4)));}
for(unsigned id:{0u,1u,2u,3u,8u,9u,5u,7u}) {LiftOverlay ui;lift_overlay_init(&ui);ui.open=1;ui.submenu=1;ui.selected=id;called=99;lift_overlay_input(&ui,id==5||id==7?OVERLAY_A:OVERLAY_RIGHT,0);assert(called==id);}
for(unsigned h:{720u,1080u})for(unsigned sub=0;sub<2;sub++)for(unsigned light=0;light<2;light++)for(unsigned pos=0;pos<lift_overlay_menu_count(sub);pos++){
unsigned id,nav;lift_overlay_menu_row(sub,pos,&id,&nav);if(!nav)continue;fixture(sub,id,light,1);char text[4096];lift_overlay_get_hud_lines(text,sizeof text);
unsigned lines=1,cols=0,maxcols=0;for(char*c=text;*c;c++){if(*c=='\n'){lines++;maxcols=std::max(cols,maxcols);cols=0;}else cols++;}maxcols=std::max(cols,maxcols);
T8::FpsHud::HudRect r{0,0,std::min(1024u,(h==720?1280u:1920u)*60/100),h,h==720?2u:3u,true};assert(lines<=24);assert(8+maxcols*6*r.scale<r.w);assert(6+lines*9*r.scale<r.h-36);
std::vector<uint8_t>b(r.w*r.h*4);T8::FpsHud::RasterizeBanner(b.data(),r,text,false,true);
auto name=std::to_string(h)+"-"+std::to_string(sub)+"-"+std::to_string(light)+"-"+std::to_string(id);std::ofstream o(name+".ppm",std::ios::binary);o<<"P6\n"<<r.w<<" "<<r.h<<"\n255\n";for(size_t k=0;k<b.size();k+=4)o.write((char*)&b[k],3);std::ofstream(name+".txt")<<text;
}}
