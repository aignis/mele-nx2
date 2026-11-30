#include <assert.h>
#include "../../runtime/switch/source/lift_overlay.c"
int main(void){LiftOverlay s;lift_overlay_init(&s);assert(s.config.apm==0);s.open=1;s.selected=1;for(unsigned i=1;i<=4;i++){lift_overlay_input(&s,OVERLAY_RIGHT,i);lift_overlay_input(&s,0,i);assert(s.config.apm==i%4);}LiftOverlayConfig c;assert(lift_overlay_parse(&c,"hud=1\napm=3\nfps=60\n"));assert(c.apm==3);uint64_t ts=0;lift_overlay_update_read_time(&ts,100,0);assert(ts==0);lift_overlay_update_read_time(&ts,100,1);lift_overlay_update_read_time(&ts,50,1);assert(ts==100);return 0;}
