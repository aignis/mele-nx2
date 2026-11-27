#include "lift_overlay.h"
#include <assert.h>
static unsigned calls;
void lift_overlay_diagnostic_action(unsigned index,int delta){assert(index==7&&delta==1);++calls;}
int main(){LiftOverlay s;lift_overlay_init(&s);s.open=1;s.submenu=1;s.selected=7;
 lift_overlay_input(&s,OVERLAY_RIGHT,1);assert(!calls);
 lift_overlay_input(&s,0,2);lift_overlay_input(&s,OVERLAY_A,3);assert(calls==1);
 lift_overlay_input(&s,OVERLAY_A,4);assert(calls==1);
 lift_overlay_input(&s,0,5);lift_overlay_input(&s,OVERLAY_A,6);assert(calls==2);
 s.submenu=0;s.selected=3;lift_overlay_input(&s,0,7);lift_overlay_input(&s,OVERLAY_A,8);assert(s.marker==1&&calls==2);
 s.submenu=1;s.selected=6;lift_overlay_input(&s,0,9);lift_overlay_input(&s,OVERLAY_DOWN,10);assert(s.selected==7);
 lift_overlay_input(&s,0,11);lift_overlay_input(&s,OVERLAY_DOWN,12);assert(s.selected==0);}
