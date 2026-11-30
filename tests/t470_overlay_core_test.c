#include "../runtime/switch/source/lift_overlay.h"
#include <assert.h>
#include <string.h>
#include <stdio.h>
static unsigned action_count;
unsigned lift_overlay_diagnostic_count(void) { return 1; }
void lift_overlay_diagnostic_action(unsigned index,int delta) { assert(index==0 && delta==1); action_count++; }
int main(void) {
 LiftOverlay s; lift_overlay_init(&s); const unsigned chord=OVERLAY_ZL|OVERLAY_ZR|OVERLAY_MINUS;
 lift_overlay_input(&s,chord,100); lift_overlay_input(&s,chord,1000000099); assert(!s.open); lift_overlay_input(&s,chord,1000000100); assert(s.open);
 assert(!(lift_overlay_input(&s,OVERLAY_A|OVERLAY_UP,1000000200)&(OVERLAY_A|OVERLAY_UP)));
 for(unsigned i=1;i<=120;i++) { lift_overlay_frame(&s,i); } assert(lift_overlay_low_ns(&s)==119);
 for(unsigned fps=30;fps<=60;fps+=10) { s.config.fps=fps;s.next_frame=0; assert(lift_overlay_pace(&s,1000)==0);assert(lift_overlay_pace(&s,1000)==1000000000ull/fps); }
 s.marker=0; s.selected=3; lift_overlay_input(&s,0,1000000300); lift_overlay_input(&s,OVERLAY_A,1000000400); assert(s.marker==1);
 action_count=0; s.submenu=4; s.selected=100; lift_overlay_input(&s,0,1000000500); lift_overlay_input(&s,OVERLAY_A,1000000600); assert(action_count==0); lift_overlay_input(&s,0,1000000601); lift_overlay_input(&s,OVERLAY_RIGHT,1000000602); assert(action_count==1);
 assert(!lift_overlay_apm_want(0,1) && !lift_overlay_apm_want(0,0)); assert(lift_overlay_apm_want(1,0) && !lift_overlay_apm_want(2,1));
 s.submenu=0; s.selected=0; lift_overlay_input(&s,0,1000000700); lift_overlay_input(&s,OVERLAY_RIGHT,1000000701); assert(s.config.hud==2);
 lift_overlay_input(&s,0,1000000702); lift_overlay_input(&s,OVERLAY_B,1000000703); assert(!s.open);
 s.io_last=100; assert(lift_overlay_auto_boost(&s,101)); assert(!lift_overlay_auto_boost(&s,1000000100));
 s.submenu=2; s.open=1; s.selected=6; s.previous=0;
 lift_overlay_input(&s,OVERLAY_RIGHT,1); assert(s.config.refresh_ms==2000);
 lift_overlay_input(&s,0,2); lift_overlay_input(&s,OVERLAY_RIGHT,3); assert(s.config.refresh_ms==500);
 lift_overlay_input(&s,0,4); lift_overlay_input(&s,OVERLAY_LEFT,5); assert(s.config.refresh_ms==2000);
 LiftOverlayConfig legacy; assert(lift_overlay_parse(&legacy,"hud=1\napm=0\nfps=60\n") && legacy.refresh_ms==1000);
 assert(!lift_overlay_parse(&legacy,"hud=1\napm=0\nfps=60\nrefresh_ms=100\n"));
 LiftOverlayConfig c={2,1,40,1000,0}, d={0}; char buf[128]; lift_overlay_format(&c,buf,sizeof(buf));assert(lift_overlay_parse(&d,buf));assert(!memcmp(&c,&d,sizeof(c)));assert(!lift_overlay_parse(&d,"hud=1\napm=0\nfps=120\n"));
 assert(lift_overlay_save(&c,"/tmp/t470-test-overlay.cfg")); memset(&d,0,sizeof(d)); assert(lift_overlay_load(&d,"/tmp/t470-test-overlay.cfg")); assert(!memcmp(&c,&d,sizeof(c))); remove("/tmp/t470-test-overlay.cfg");
 lift_overlay_format_mark(buf,sizeof(buf),17,12345); assert(!strcmp(buf,"OVERLAY MARK tramo=17 ts=12345"));
 return 0;
}
