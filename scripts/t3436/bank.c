/* T3436: real runtime/exit/OFF coordinator; controlled capture.cpp snapshot and
 * ticket/writer completion. Based on T3350 scene adapter; no Horizon claims. */
#include "lift_capture_context.h"
#include "lift_capture_exit.h"
#include "lift_off_bench.h"
#include <assert.h>
#include <errno.h>
#include <string.h>
#include <stdio.h>
static const char *test;
static LiftCaptureArm snapshot;
static int retired,finished,requested,finalized;
uint64_t r0seg_generation_value(void){return 6;}
int lift_diag_enabled(void){return 0;}
int lift_telemetry_errno(void){return 0;}
const char *lift_session_build(void){return "11111111111111111111111111111111";}
const char *lift_session_run(void){return "22222222222222222222222222222222";}
int lift_session_path(char*p,size_t n,const char*s){snprintf(p,n,"%s",s);return 1;}
void lift_capture_exit_finalize(void){++finalized;}
void lift_r0v3_request_capture(void){assert(!requested++);snapshot=(LiftCaptureArm){.generation=7,.state=LIFT_ARM_REQUESTED};}
int lift_capture_cp_transition(uint64_t g){assert(g==7);return 1;}
int lift_capture_cp_arm_snapshot(LiftCaptureArm*out){*out=snapshot;return strcmp(test,"snapshot-missing")!=0;}
int lift_capture_cp_status(void){return finished;}
static void retire(int fail){
 assert(!retired++);
 for(int i=0;i<8;i++)if(fail)lift_capture_io_fail("fixture_unstarted",ECANCELED);
 else{char name[40];snprintf(name,sizeof name,"fixture-%d.json",i);FILE*f=lift_capture_io_open(name,"w");assert(f);fputs("{}\n",f);assert(!lift_capture_io_close(f));}
 lift_capture_image_ready();
}
void lift_capture_cp_cancel(const char*s){assert(s);retire(1);}
int lift_capture_cp_drained(void){return retired&&lift_capture_exit_closed();}
int main(int argc,char**argv){
 assert(argc==2);test=argv[1];assert(lift_capture_mark_prepare(1,1000000000));lift_capture_mark_commit();
 lift_off_bench_poll(101000);assert(lift_capture_phase()==LIFT_CAPTURE_TRANSITION);
 lift_off_bench_poll(101001);assert(lift_capture_phase()==LIFT_CAPTURE_JOINT&&requested==1);
 int ok=!strcmp(test,"success"),reject=!strcmp(test,"reject"),consumed=!strcmp(test,"consumed-timeout");
 if(strcmp(test,"unconsumed-timeout"))snapshot.state=consumed?LIFT_ARM_CONSUMED:reject?LIFT_ARM_REJECTED:LIFT_ARM_ACCEPTED;
 if(snapshot.state>=LIFT_ARM_ACCEPTED){snapshot.config='3';snapshot.mode=6;}
 if(reject){snapshot.config=0;snapshot.mode=0;snapshot.error=EINVAL;}
 if(!strcmp(test,"bad-mode"))snapshot.mode=5;
 if(!strcmp(test,"stale"))snapshot.generation=6;
 if(!strcmp(test,"partial-timeout"))snapshot.admitted=2;
 if(!strcmp(test,"false-complete"))finished=1;
 if(ok){snapshot.admitted=3;finished=1;retire(0);}
 lift_off_bench_poll(101002);
 if(lift_capture_phase()==LIFT_CAPTURE_JOINT)lift_off_bench_poll(131001);
 assert(lift_capture_phase()==LIFT_CAPTURE_DRAIN);
 uint64_t mark=0;assert(lift_capture_image_claim(&mark));unsigned char pixels[4]={1,2,3,255};assert(lift_capture_image_save(pixels,1,1,0,mark,2000000000,4));
 assert(lift_capture_exit_closed());lift_off_bench_poll(131002);assert(lift_capture_phase()==LIFT_CAPTURE_CLOSED);assert(!!lift_capture_exit_error()==!ok);
 assert(!lift_capture_exit_poll(131002));lift_capture_exit_presented(131002);assert(lift_capture_exit_poll(133002));assert(finalized==1);
 // A session terminator is present in every case, including all failures.
 FILE*f=fopen("scene-lines.log","a");fputs("RUN_END\n",f);fclose(f);
 printf("PASS %s error=%d reason=%s\n",test,lift_capture_exit_error(),lift_capture_phase_reason());
}
