#include <assert.h>
#include "lift_overlay.c"
void lift_trace_capture_action(void){}
int main(void){
 LiftOverlay s;lift_overlay_init(&s);s.open=1;s.submenu=1;
 const unsigned count=overlay_menu_count(1);
 for(unsigned direction=0;direction<2;direction++)for(unsigned step=0;step<count*2;step++){
  char rows[12][128]={{0}},out[1105]="Menu rapido\nFPS";
  for(unsigned i=0;i<count;i++)snprintf(rows[i],128,"ROW%02u\nsecond line",i);
  overlay_menu_rows(out,sizeof out,rows,1,s.selected);
  char needle[32];snprintf(needle,sizeof needle,"> ROW%02u ",s.selected);assert(strstr(out,needle));
  unsigned lines=1;for(char *c=out;*c;c++)if(*c=='\n')lines++;assert(lines<=9);
  lift_overlay_input(&s,0,0);lift_overlay_input(&s,direction?OVERLAY_UP:OVERLAY_DOWN,0);assert(s.selected<count);
 }
 s.selected=0;lift_overlay_input(&s,0,0);lift_overlay_input(&s,OVERLAY_UP,0);assert(s.selected==count-1);
 lift_overlay_input(&s,0,0);lift_overlay_input(&s,OVERLAY_DOWN,0);assert(s.selected==0);
 char empty[12][128]={{0}},out[1105]="";overlay_menu_rows(out,sizeof out,empty,1,count-1);assert(strstr(out,"> No disponible"));
 printf("PASS trace=%d rows=%u full up/down twice, wrap, first/last, multiline and unavailable\n",LIFT_RUNTIME_TRACE,count);
}
