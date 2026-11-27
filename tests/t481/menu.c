#include "../../runtime/switch/source/lift_overlay.h"
#include <assert.h>
#include <string.h>
static unsigned resets, actions;
void t8_diag_reset(void){resets++;}
unsigned lift_overlay_diagnostic_count(void){return 6;}
void lift_overlay_diagnostic_action(unsigned i,int d){assert((i<4 && d==1)||(i==5 && d==1));actions++;}
static void press(LiftOverlay*s,unsigned b){lift_overlay_input(s,0,2000000000);lift_overlay_input(s,b,2000000001);}
int main(void){char log[128];lift_overlay_format_change(log,sizeof log,123,"Monitor",1,2);assert(!strcmp(log,"OVERLAY CHANGE ts=123 option=Monitor old=1 new=2"));LiftOverlay s;lift_overlay_init(&s);s.open=1;press(&s,OVERLAY_RIGHT);assert(s.config.hud==2);for(int i=0;i<4;i++)press(&s,OVERLAY_DOWN);assert(s.selected==4);press(&s,OVERLAY_A);assert(s.submenu&&s.selected==0);press(&s,OVERLAY_RIGHT);assert(actions==1);press(&s,OVERLAY_B);assert(!s.submenu&&s.selected==4);press(&s,OVERLAY_DOWN);press(&s,OVERLAY_A);assert(resets==1&&s.config.hud==1&&s.config.apm==0&&s.config.fps==60);press(&s,OVERLAY_B);assert(!s.open);return 0;}
