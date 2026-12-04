/* Existing observer bank adapter: absent anchors, readiness remains unknown. */
#include "lift_scene_calibration_abi.h"
#include <stdio.h>
#include <assert.h>
int lift_scene_read_guest(void*a,uint64_t b,void*c,size_t n){(void)a;(void)b;(void)c;(void)n;return 0;}
const LiftCalLayout*lift_scene_layout(void){static LiftCalLayout l;return &l;}
int lift_scene_anchors(void){return 0;}
LiftSceneWitness lift_cal_scene(LiftCalRead f,void*a,const LiftCalLayout*l){(void)f;(void)a;(void)l;assert(0);LiftSceneWitness s={0};return s;}
int lift_scene_json(char*p,size_t n,const LiftSceneWitness*s){return snprintf(p,n,"{\"valid\":%u,\"scene_ready\":null}",s->valid);}
void lift_session_log_line(const char*s){FILE*f=fopen("scene-lines.log","a");assert(f);fprintf(f,"%s\n",s);fclose(f);}
