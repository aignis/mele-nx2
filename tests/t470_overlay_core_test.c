#include "../runtime/switch/source/lift_overlay.h"
#include <assert.h>
#include <string.h>
int main(void) {
 LiftOverlay s; lift_overlay_init(&s); const unsigned chord=OVERLAY_ZL|OVERLAY_ZR|OVERLAY_MINUS;
 lift_overlay_input(&s,chord,100); lift_overlay_input(&s,chord,1000000099); assert(!s.open); lift_overlay_input(&s,chord,1000000100); assert(s.open);
 assert(!(lift_overlay_input(&s,OVERLAY_A|OVERLAY_UP,1000000200)&(OVERLAY_A|OVERLAY_UP)));
 for(unsigned i=1;i<=120;i++) { lift_overlay_frame(&s,i); } assert(lift_overlay_low_ns(&s)==119);
 for(unsigned fps=30;fps<=60;fps+=10) { s.config.fps=fps;s.next_frame=0; assert(lift_overlay_pace(&s,1000)==0);assert(lift_overlay_pace(&s,1000)==1000000000ull/fps); }
 s.io_last=100; assert(lift_overlay_auto_boost(&s,101)); assert(!lift_overlay_auto_boost(&s,1000000100));
 LiftOverlayConfig c={2,1,40}, d={0}; char buf[128]; lift_overlay_format(&c,buf,sizeof(buf));assert(lift_overlay_parse(&d,buf));assert(!memcmp(&c,&d,sizeof(c)));assert(!lift_overlay_parse(&d,"hud=1\napm=0\nfps=120\n"));
 return 0;
}
