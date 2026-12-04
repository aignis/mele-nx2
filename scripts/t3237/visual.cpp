#define VK_NO_PROTOTYPES
#include "t8_fps_hud.h"
#include "lift_capture_exit.h"
#include <cassert>
#include <thread>
#include <vector>
extern "C" unsigned bank_open();
extern "C" const char* lift_r0v3_status_text();
extern "C" const char* lift_scene_status_text();
extern "C" unsigned bank_exit_expected();extern "C" unsigned bank_exit_finished();extern "C" unsigned bank_exit_opened();
extern "C" unsigned lift_overlay_revision(){return (lift_capture_exit_revision()<<24)^(lift_capture_exit_closed()?0x40000000u:0)^unsigned(std::strlen(lift_r0v3_status_text()));}
extern "C" int t8_diag_get_breakdown(T8DiagBreakdown* p){*p={};return 1;}
static T8::FpsHud::State hud;static FILE* trace;static unsigned sequence;
static void json(FILE* f,const char* s){fputc('"',f);for(;*s;++s){if(*s=='"'||*s=='\\')fputc('\\',f);if(*s=='\n'){fputs("\\n",f);continue;}fputc(*s,f);}fputc('"',f);}
extern "C" uint64_t bank_visual_now_ns(){return T8::FpsHud::State::NowNs();}
static uint64_t now_ms(){return T8::FpsHud::State::NowNs()/1000000;}
extern "C" void bank_visual_present(const char* label){
 assert(!bank_open());if(!trace)trace=fopen("visual-trace.jsonl","w");assert(trace);
 const uint64_t now=T8::FpsHud::State::NowNs();std::vector<uint8_t> staging(T8::FpsHud::kMaxHudW*T8::FpsHud::kMaxHudH*4);hud.dirty=true;
 assert(hud.UpdateAndRasterize(now,{1280,720},VK_FORMAT_R8G8B8A8_UNORM,staging.data()));auto r=hud.cached_rect;assert(std::strstr(hud.text,lift_r0v3_status_text()));
 std::vector<uint8_t> frame(1280*720*3);for(unsigned y=0;y<720;++y)for(unsigned x=0;x<1280;++x){auto i=(y*1280+x)*3;frame[i]=20+x/64;frame[i+1]=35+y/24;frame[i+2]=52+x/80;}
 for(unsigned y=0;y<r.h;++y)for(unsigned x=0;x<r.w;++x){auto a=(y*r.w+x)*4,b=((y+r.y)*1280+x+r.x)*3;for(unsigned c=0;c<3;++c)frame[b+c]=staging[a+c];}
 char path[128];snprintf(path,sizeof path,"%s.ppm",label);FILE* file=fopen(path,"wb");assert(file);fprintf(file,"P6\n1280 720\n255\n");assert(fwrite(frame.data(),1,frame.size(),file)==frame.size());assert(!fclose(file));
 // The bank framebuffer is published before acknowledging the exact drawn revision.
 const uint64_t presented=T8::FpsHud::State::NowNs();hud.Presented(presented);const bool final=lift_capture_exit_closed();fprintf(trace,"{\"kind\":\"present\",\"sequence\":%u,\"time_ms\":%llu,\"revision\":%u,\"menu_open\":false,\"final\":%s,\"text\":",sequence++,(unsigned long long)(presented/1000000),hud.drawn_exit_revision,final?"true":"false");json(trace,hud.text);fputs(",\"status_text\":",trace);json(trace,lift_r0v3_status_text());fputs("}\n",trace);fflush(trace);
}
extern "C" void bank_visual_result(){
 assert(lift_capture_exit_closed());assert(bank_exit_expected()==8&&bank_exit_finished()==8&&bank_exit_opened()==0);assert((lift_capture_exit_error()!=0)==(std::getenv("T3237_FRAME_FULL")!=nullptr));bank_visual_present("result");const auto first=now_ms();assert(!lift_capture_exit_poll(first));std::this_thread::sleep_for(std::chrono::milliseconds(2100));bank_visual_present("result-hold");const auto last=now_ms();assert(lift_capture_exit_poll(last));fprintf(trace,"{\"kind\":\"exit_decision\",\"time_ms\":%llu,\"revision\":%u,\"allow_exit\":true,\"writers_closed\":true,\"expected_streams\":%u,\"finished_streams\":%u,\"open_streams\":%u,\"error_code\":%d}\n",(unsigned long long)last,lift_capture_exit_revision(),bank_exit_expected(),bank_exit_finished(),bank_exit_opened(),lift_capture_exit_error());assert(!fclose(trace));
}
