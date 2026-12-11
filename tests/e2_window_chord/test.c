#include <switch.h>
#include <assert.h>
#include <stdio.h>
#include <stdint.h>
#include "lift_render_job.h"
#include "lift_exit_chord.h"
static NWindow window; static int dim_result,crop_result,step,initialized,held_arg,pressed_arg,connected_arg;
NWindow *nwindowGetDefault(void){assert(step++==0);return &window;}
Result nwindowSetDimensions(NWindow *w,uint32_t x,uint32_t y){assert(step++==1 && w==&window && x==1920 && y==1080);return dim_result;}
Result nwindowSetCrop(NWindow *w,int l,int t,int r,int b){assert(step++==2 && w==&window && !l && !t && !r && !b);return crop_result;}
int lift_vc_init(void *w,uint32_t x,uint32_t y,void *g,size_t s){assert(step++==3 && w==&window && x==1920 && y==1080 && g && s==123);initialized++;return 0;}
void lift_vc_shutdown(void){} int lift_vc_present(uint32_t b,uint64_t a){(void)b;(void)a;return 0;}
void lift_render_set_sink(LiftRenderSink f,void *p){(void)f;(void)p;} void lift_render_set_guest(const uint8_t *g,uint64_t s){(void)g;(void)s;}
int me1_lift_exit_update(int held,int pressed,int connected){held_arg=held;pressed_arg=pressed;connected_arg=connected;return held && pressed && connected;}
void lift_gfx_install(const uint8_t *,uint64_t,uint32_t); void lift_vc_bridge_stop(void);
int main(void){uint8_t data[123]={0};
 assert(!lift_exit_chord_update(1,1,1,2,1) && !held_arg && !pressed_arg && connected_arg);
 assert(!lift_exit_chord_update(2,2,1,2,1) && !held_arg && !pressed_arg);
 assert(lift_exit_chord_update(3,2,1,2,1) && held_arg && pressed_arg);
 assert(lift_exit_chord_update(3,1,1,2,1));
 assert(!lift_exit_chord_update(3,0,1,2,1) && held_arg && !pressed_arg);
 assert(!lift_exit_chord_update(3,3,1,2,0) && !connected_arg);
 lift_gfx_install(data,sizeof data,0);assert(initialized==1 && step==4);lift_vc_bridge_stop();
 step=0;dim_result=9;lift_gfx_install(data,sizeof data,0);assert(step==4 && initialized==2);lift_vc_bridge_stop();
 step=0;dim_result=0;crop_result=7;lift_gfx_install(data,sizeof data,0);assert(step==4 && initialized==3);lift_vc_bridge_stop();
 puts("WINDOW_CHORD_PASS");return 0;}
