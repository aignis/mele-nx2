#include "lift_capture_context.h"
#include "lift_capture_exit.h"
#include "lift_off_bench.h"
#include <assert.h>
#include <string.h>
#include <stdlib.h>
static unsigned requests,cancels,transition_calls,finished,finalized;
static int transition_ready;
uint64_t r0seg_generation_value(void){return 17;}
void lift_r0v3_request_capture(void){assert(lift_capture_phase()==LIFT_CAPTURE_JOINT);requests++;}
int lift_scene_observe(unsigned a,uint64_t b,uint64_t c,uint64_t d,uint64_t e){return 1;}
const char *lift_session_build(void){return "11111111111111111111111111111111";}
const char *lift_session_run(void){return "22222222222222222222222222222222";}
int lift_session_path(char *out,size_t cap,const char *name){snprintf(out,cap,"%s/%s",getenv("BANK_OUT"),name);return 1;}
int lift_telemetry_errno(void){return 0;}
int lift_capture_image_arm(uint64_t mark){return 1;}
void lift_capture_image_ready(void){}
int lift_diag_enabled(void){return 0;}
int lift_capture_cp_transition(uint64_t g){assert(g==18);assert(lift_capture_phase()==LIFT_CAPTURE_TRANSITION);transition_calls++;return transition_ready;}
int lift_capture_cp_status(void){return finished;}
int lift_capture_cp_drained(void){return finished;}
void lift_capture_cp_cancel(const char *reason){cancels++;}
void lift_capture_exit_finalize(void){finalized++;}
static void streams(void){for(unsigned i=0;i<8;i++){FILE*f=tmpfile();assert(f);assert(lift_capture_io_adopt(f));assert(!lift_capture_io_close(f));}}
int main(int argc,char **argv){
 assert(lift_capture_mark_prepare(1,1000000000));assert(!lift_capture_mark_prepare(2,2000000000));
 lift_capture_mark_commit();lift_capture_mark_commit();
 assert(lift_capture_phase()==LIFT_CAPTURE_OFF&&!requests&&!lift_capture_mark_ready());
 lift_off_bench_poll(100999);assert(lift_capture_phase()==LIFT_CAPTURE_OFF&&!requests&&!transition_calls);
 if(!strcmp(argv[1],"early")){
  lift_off_bench_finish(101000);lift_capture_sequence_abort(101000,"premature_user_exit");assert(cancels==1&&!requests);
 }else{
  lift_off_bench_poll(101000);assert(lift_capture_phase()==LIFT_CAPTURE_TRANSITION&&!requests);
  lift_off_bench_poll(101001);assert(transition_calls==1&&!requests);
  if(!strcmp(argv[1],"transition-timeout")){
   lift_off_bench_poll(111000);assert(cancels==1&&!requests);
  }else{
   transition_ready=1;lift_off_bench_poll(101002);assert(requests==1&&lift_capture_joint_streams_begin());
   if(!strcmp(argv[1],"missing-C3")){lift_off_bench_poll(131002);assert(cancels==1);}
   else{finished=1;lift_off_bench_poll(101003);assert(lift_capture_phase()==LIFT_CAPTURE_DRAIN);}
  }
 }
 assert(!lift_capture_exit_poll(999999)&&!finalized);
 if(!strcmp(argv[1],"drain-timeout")){
  lift_off_bench_poll(111003);assert(lift_capture_phase()==LIFT_CAPTURE_FAILED);assert(!lift_capture_exit_poll(999999));
 }
 streams();finished=1;lift_off_bench_poll(132000);assert(lift_capture_exit_closed());
 assert(!lift_capture_exit_poll(132000)&&finalized==1);lift_capture_exit_presented(132000);
 assert(lift_capture_exit_poll(134000)&&lift_capture_exit_poll(134001)&&finalized==1);
 printf("PASS %s requests=%u cancel=%u final=%u reason=%s\n",argv[1],requests,cancels,finalized,lift_capture_phase_reason());
}
