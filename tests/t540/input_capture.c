#include "lift_overlay.h"
#include <assert.h>
#include <stdio.h>
static void sample(LiftOverlay *s,uint64_t raw,int captured) {
 uint64_t buttons=raw; int32_t lx=-32768,ly=32767,rx=12345,ry=-23456;
 lift_overlay_filter_pad(s,&buttons,&lx,&ly,&rx,&ry);
 if(captured) assert(!buttons && !lx && !ly && !rx && !ry);
 else assert(buttons==raw && lx==-32768 && ly==32767 && rx==12345 && ry==-23456);
}
int main(void) {
 LiftOverlay s; lift_overlay_init(&s);
 const unsigned chord=OVERLAY_ZL|OVERLAY_ZR|OVERLAY_MINUS;
 sample(&s,~0ull,0);
 lift_overlay_input(&s,chord,1);lift_overlay_input(&s,chord,1000000001ull);assert(s.open);
 sample(&s,~0ull,1); /* includes every button, not just menu navigation */
 lift_overlay_input(&s,0,1000000002ull);sample(&s,0,1);
 s.selected=4;lift_overlay_input(&s,OVERLAY_A,1000000003ull);assert(s.submenu);sample(&s,1ull<<63,1);
 lift_overlay_input(&s,0,1000000004ull);lift_overlay_input(&s,OVERLAY_B,1000000005ull);assert(s.open && !s.submenu);sample(&s,OVERLAY_B,1);
 lift_overlay_input(&s,0,1000000006ull);lift_overlay_input(&s,OVERLAY_B,1000000007ull);assert(!s.open);
 sample(&s,OVERLAY_B,1);sample(&s,OVERLAY_B,1);sample(&s,0,1);sample(&s,OVERLAY_B,0);
 lift_overlay_input(&s,0,2000000000ull);lift_overlay_input(&s,chord,2000000001ull);lift_overlay_input(&s,chord,3000000001ull);assert(s.open);sample(&s,chord,1);
 lift_overlay_input(&s,0,3000000002ull);lift_overlay_input(&s,chord,3000000003ull);lift_overlay_input(&s,chord,4000000003ull);assert(!s.open);
 sample(&s,chord,1);sample(&s,0,1);sample(&s,~0ull,0);
 puts("T540 PASS open/submenu/B-close/chord-close/all-buttons/sticks/release/restore");
}
