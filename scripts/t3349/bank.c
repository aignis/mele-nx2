#include "lift_scene_calibration_abi.h"
#include "lift_scene_result.h"
#include "lift_capture_context.h"
#include <assert.h>
#include <string.h>
#include <stdio.h>
#include <errno.h>
FILE* __real_fopen(const char*,const char*);
static const char* mode;static unsigned off_count,error_count,reads;static char log_line[1024];
const char*lift_session_build(void){return !strcmp(mode,"identity")?"INVALID":"11111111111111111111111111111111";}
const char*lift_session_run(void){return "22222222222222222222222222222222";}
void lift_session_log_line(const char*s){if(strstr(s,"CAPTURE_SCENE"))snprintf(log_line,sizeof log_line,"%s",s);}
FILE* __wrap_fopen(const char*p,const char*m){if(!strcmp(mode,"io")&&!strcmp(p,"scene-mark.json"))return __real_fopen("/dev/full","w");return __real_fopen(p,m);}
int lift_session_path(char*p,size_t n,const char*name){if(!strcmp(mode,"path"))return 0;snprintf(p,n,"%s",name);return 1;}
int lift_scene_read_guest(void*a,uint64_t b,void*c,size_t n){(void)a;(void)b;(void)c;(void)n;return 0;}
const LiftCalLayout*lift_scene_layout(void){static LiftCalLayout l;return &l;}
int lift_scene_anchors(void){return strcmp(mode,"absent")!=0;}
LiftSceneWitness lift_cal_scene(LiftCalRead f,void*a,const LiftCalLayout*l){(void)f;(void)a;(void)l;reads++;LiftSceneWitness s={0};s.valid=!strcmp(mode,"valid");s.point.identity.reads=!strcmp(mode,"budget")?LIFT_CAL_READS:4;s.point.identity.bytes=32;snprintf(s.point.errors[0],64,"%s",!strcmp(mode,"budget")?"read_budget_exhausted":s.valid?"":!strcmp(mode,"signal")?"readiness_signal_unavailable":"invalid_data");return s;}
int lift_scene_json(char*p,size_t n,const LiftSceneWitness*s){return snprintf(p,n,"{\"valid\":%u,\"scene_ready\":null}",s->valid);}
uint64_t r0seg_generation_value(void){return 6;}
void lift_off_bench_mark(uint64_t ms){assert(ms==1000);off_count++;}
void lift_capture_io_report(const char*s,int e){(void)s;(void)e;error_count++;}
void lift_off_bench_finish(uint64_t n){(void)n;}
void lift_r0v3_request_capture(void){}
int lift_capture_exit_active(void){return 1;}
int lift_capture_exit_closed(void){return 1;}
int main(int argc,char**argv){assert(argc==2);mode=argv[1];assert(lift_capture_mark_prepare(1,1000000000));lift_capture_mark_commit();lift_capture_mark_commit();assert(off_count==1);assert(lift_capture_reserved_id()==1000000000&&lift_capture_reserved_generation()==7);LiftSceneResult r;assert(lift_scene_result(2,&r));int incomplete=!strcmp(mode,"identity")||!strcmp(mode,"path")||!strcmp(mode,"io");assert(!!error_count==incomplete);assert(r.observation_valid==!strcmp(mode,"valid"));assert(r.budget_exhausted==!strcmp(mode,"budget"));assert(strstr(log_line,"scene_ready=null")&&strstr(log_line,"physical_context_complete=0"));assert(strstr(log_line,incomplete?"acquisition_complete=0":"acquisition_complete=1"));assert(reads<=1);if(!strcmp(mode,"io"))assert(!strcmp(r.receipt_reason,"write_flush_sync_close_failed"));FILE*f=fopen("result.txt","w");fprintf(f,"%s\nreason=%s receipt_reason=%s\n",log_line,r.reason,r.receipt_reason);fclose(f);puts(log_line);}
