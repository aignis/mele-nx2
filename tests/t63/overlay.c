#include <assert.h>
#include "../../runtime/switch/source/lift_overlay.h"
static unsigned selected;static int value;
void lift_overlay_diagnostic_action(unsigned index,int delta){selected=index;value+=delta;}
int main(void){LiftOverlay s;lift_overlay_init(&s);s.open=1;s.submenu=1;s.selected=7;
lift_overlay_input(&s,OVERLAY_DOWN,1);assert(s.selected==8);
lift_overlay_input(&s,0,2);lift_overlay_input(&s,OVERLAY_RIGHT,3);assert(selected==8&&value==1);
lift_overlay_input(&s,0,4);lift_overlay_input(&s,OVERLAY_LEFT,5);assert(value==0);
lift_overlay_input(&s,0,6);lift_overlay_input(&s,OVERLAY_DOWN,7);assert(s.selected==9);
lift_overlay_input(&s,0,8);lift_overlay_input(&s,OVERLAY_RIGHT,9);assert(selected==9&&value==1);
lift_overlay_input(&s,0,10);lift_overlay_input(&s,OVERLAY_LEFT,11);assert(value==0);
lift_overlay_input(&s,0,12);lift_overlay_input(&s,OVERLAY_DOWN,13);assert(s.selected==10);
unsigned resolution=s.config.resolution;lift_overlay_input(&s,0,20);lift_overlay_input(&s,OVERLAY_RIGHT,21);assert(s.config.resolution==(resolution^1));lift_overlay_input(&s,0,22);lift_overlay_input(&s,OVERLAY_DOWN,23);assert(s.selected==0);return 0;}
