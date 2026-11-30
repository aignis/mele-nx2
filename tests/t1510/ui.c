#include <assert.h>
#include <stdint.h>
static unsigned marks;static uint64_t mark_time;static const char *state="ARMED";
#include "../../runtime/switch/source/lift_overlay.c"
int pf_switch_mark(unsigned id,uint64_t ns){marks=id;mark_time=ns;return 0;}
const char *pf_switch_status(void){return state;}

int main(void){LiftOverlay s;lift_overlay_init(&s);assert(!s.config.apm);s.open=1;s.selected=3;assert(!marks);lift_overlay_input(&s,OVERLAY_A,123);assert(marks==1&&mark_time==123);lift_overlay_input(&s,0,124);s.selected=1;lift_overlay_input(&s,OVERLAY_RIGHT,125);assert(s.config.apm==1);lift_overlay_input(&s,0,126);state="RUN";lift_overlay_input(&s,OVERLAY_RIGHT,127);assert(s.config.apm==1);lift_overlay_input(&s,0,128);s.selected=5;lift_overlay_input(&s,OVERLAY_A,129);assert(s.config.apm==1);return 0;}
