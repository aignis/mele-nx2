#define VK_NO_PROTOTYPES
#include "t8_fps_hud.h"
#include "lift_capture_exit.h"
#include <cassert>
#include <vector>
extern "C" unsigned lift_overlay_revision(){return lift_capture_exit_revision()+(lift_capture_exit_closed()?0x10000:0);}
extern "C" void lift_overlay_get_hud_lines(char* p,size_t n){snprintf(p,n,"Captura %s",lift_capture_exit_closed()?"guardada - 3/3":"en curso - 2/3");}
extern "C" int t8_diag_get_breakdown(T8DiagBreakdown* p){*p={};return 1;}
int main(){
 using namespace T8::FpsHud;State old,ready;std::vector<uint8_t> pixels(kMaxHudW*kMaxHudH*4);
 assert(lift_capture_exit_begin(1));FILE* f=lift_capture_io_open("/tmp/t3179-hud.txt","w");assert(f);
 assert(old.UpdateAndRasterize(1,{1280,720},VK_FORMAT_R8G8B8A8_UNORM,pixels.data()));assert(!old.drawn_exit_ready);
 assert(!lift_capture_io_close(f));old.Presented(100000000);assert(!lift_capture_exit_poll(5000));
 assert(ready.UpdateAndRasterize(100000001,{1280,720},VK_FORMAT_R8G8B8A8_UNORM,pixels.data()));assert(ready.drawn_exit_ready);
 unsigned rev=ready.drawn_exit_revision;lift_capture_io_report("late close",5);ready.Presented(6000000000);assert(!lift_capture_exit_poll(10000));assert(rev!=lift_capture_exit_revision());
 assert(ready.UpdateAndRasterize(10000000001,{1280,720},VK_FORMAT_R8G8B8A8_UNORM,pixels.data()));ready.Presented(11000000000);assert(!lift_capture_exit_poll(12999));assert(lift_capture_exit_poll(13000));puts("PASS cached frame readiness, stale revision, redraw and actual presented timer");
}

