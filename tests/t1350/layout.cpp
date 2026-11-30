#include "lift_overlay.h"
#include "lift_instrumentation.h"
#include "t8_fps_hud.h"
#include <cassert>
#include <cstdio>
#include <cstring>
#include <string>
#include <vector>
extern "C" int t8_diag_get_breakdown(T8DiagBreakdown*b){*b={};return 0;}
static unsigned last_id=999,actions;
extern "C" void lift_overlay_diagnostic_action(unsigned id,int){last_id=id;++actions;}
extern "C" unsigned lift_overlay_diagnostic_count(){return 10;}
extern "C" void lift_overlay_diagnostic_line(unsigned id,char *out,size_t n){snprintf(out,n,"modo %u / contador 12345",id);}
static void press(LiftOverlay &s,unsigned key){lift_overlay_input(&s,0,1);lift_overlay_input(&s,key,2);}
int main(int argc,char**argv){assert(argc==2);uint64_t last=0;lift_overlay_update_read_time(&last,100,0);assert(last==0);lift_overlay_update_read_time(&last,100,8);assert(last==100);lift_overlay_update_read_time(&last,99,8);assert(last==100);lift_overlay_update_read_time(&last,101,1);assert(last==101);LiftOverlay s;lift_overlay_init(&s);s.open=1;
press(s,OVERLAY_A);assert(s.submenu==1&&s.selected==1);press(s,OVERLAY_LEFT);assert(s.config.apm==3);press(s,OVERLAY_RIGHT);assert(s.config.apm==0);
press(s,OVERLAY_DOWN);assert(s.selected==2);press(s,OVERLAY_B);assert(!s.submenu&&s.selected==1001);press(s,OVERLAY_DOWN);press(s,OVERLAY_A);assert(s.submenu==2&&s.selected==0);press(s,OVERLAY_B);press(s,OVERLAY_DOWN);press(s,OVERLAY_A);assert(s.submenu==3);
// Informational counters cannot become selected. Capture disabled under light mode.
s.config.instrumentation=1;lift_instrumentation_set(1);s.selected=3;press(s,OVERLAY_DOWN);assert(s.selected==11);unsigned before=actions;s.selected=107;press(s,OVERLAY_A);assert(actions==before);lift_instrumentation_set(0);s.config.instrumentation=0;
s.submenu=4;s.selected=101;press(s,OVERLAY_RIGHT);assert(last_id==1);s.selected=108;press(s,OVERLAY_LEFT);assert(last_id==8);
for(unsigned height:{720u,1080u})for(unsigned group=0;group<5;group++)for(unsigned pos=0;pos<lift_overlay_menu_count(group);pos++){
 unsigned id,nav;assert(lift_overlay_menu_row(group,pos,&id,&nav));if(!nav)continue;
 s.submenu=group;s.selected=id;s.marker=9;s.config.apm=3;s.config.resolution=1;s.resolution_applied=0;
 LiftOverlayMenuStatus st={"FPS 29.7 / 33.7 ms\nCPU 998 GPU 1007 MHz / Bateria 83%","Solicitado: Normal / aplicado: Carga\nRespuesta APM rc=00001234 / intento 3/3\nAntes CPU 998 GPU 1007 MHz\nConsulta CPU=00000000 GPU=00000000\nDespues CPU 998 GPU 1007 MHz\nConsulta CPU=00000000 GPU=00000000\nDock / frecuencias consultadas",1,1};
 auto g=lift_hud_geometry(height==720?1280:1920,height);char text[32768];lift_overlay_format_menu(&s,&st,g.columns,g.rows,text,sizeof text);assert(!strstr(text,"ERROR viewport")&&!strstr(text,"ERROR buffer"));assert(strstr(text,"> "));assert(strstr(text,"ERROR guardado")&&strstr(text,"ERROR resolucion"));
 // Sweep reduced viewports too: report shortage explicitly, or retain selection.
 for(unsigned budget=1;budget<=g.rows;budget++){
  char reduced[32768];lift_overlay_format_menu(&s,&st,g.columns,budget,reduced,sizeof reduced);
  if(strncmp(reduced,"ERROR",5)){assert(strstr(reduced,"> "));unsigned lines=1;for(char*c=reduced;*c;c++)if(*c=='\n')++lines;assert(lines<=budget);}
 }
 char tiny[12];memset(tiny,0xAA,sizeof tiny);lift_overlay_format_menu(&s,&st,g.columns,g.rows,tiny,sizeof tiny);assert(!strncmp(tiny,"ERROR",5)&&tiny[11]==0);
 unsigned rows=1,cols=0;for(char*c=text;*c;c++){if(*c=='\n'){++rows;cols=0;}else assert(++cols<=g.columns);}assert(rows<=g.rows);
 std::vector<unsigned char> pixels(size_t(g.width)*g.height*4+128,0xCD);T8::FpsHud::HudRect rect{0,0,g.width,g.height,g.scale,true};assert(T8::FpsHud::RasterizeBanner(pixels.data()+64,rect,text,false,true));for(unsigned i=0;i<64;i++)assert(pixels[i]==0xCD&&pixels[pixels.size()-1-i]==0xCD);
 std::string base=std::string(argv[1])+"/"+std::to_string(height)+"-g"+std::to_string(group)+"-id"+std::to_string(id);FILE*f=fopen((base+".txt").c_str(),"wb");fputs(text,f);fclose(f);
 if(pos==0){f=fopen((base+".ppm").c_str(),"wb");fprintf(f,"P6\n%u %u\n255\n",g.width,g.height);for(size_t i=64;i<pixels.size()-64;i+=4)fwrite(pixels.data()+i,1,3,f);fclose(f);}
}
printf("PASS navigation, stable actions, unavailable capture, wrapped viewport and renderer at 720p/1080p\n");}
