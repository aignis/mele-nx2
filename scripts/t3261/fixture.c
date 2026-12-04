#include "lift_session.h"
#include "lift_capture_exit.h"
#include "lift_off_bench.h"
#include <assert.h>
#include <stdio.h>
#include <string.h>
#include <unistd.h>
#include <errno.h>
extern void lift_profile_mark(uint64_t);
extern void lift_session_close_files(void);
static unsigned elapsed,finalized;
static int diagnostic,inject_fail;
FILE *__real_fopen(const char*,const char*);
FILE *__wrap_fopen(const char*p,const char*m){return __real_fopen(inject_fail&&strstr(p,"off-autobench.jsonl")?"/dev/full":p,m);}
int lift_diag_enabled(void){return diagnostic;}
void pf_switch_stop(void){}
void lift_capture_exit_finalize(void){++finalized;lift_session_end();lift_session_close_files();}
static int profile(char*out,size_t cap,void*ctx){(void)ctx;return snprintf(out,cap,"frames=%u cpu_main_ms=2000 cpu_cp_ms=3000 clk_cpu_mhz=998 clk_gpu_mhz=1007 clk_emc_mhz=3200",elapsed/100);}
int main(int argc,char**argv){
 assert(argc==2);int fail=!strcmp(argv[1],"fail");diagnostic=!strcmp(argv[1],"diag");
 assert(lift_session_reserve("runs","32583258325832583258325832583258",1,2));
 char path[512];assert(lift_session_path(path,sizeof path,"t8-telemetry.log"));assert(lift_session_attach_path(path));lift_profile_register(profile,0);
 inject_fail=fail;
 lift_session_log_line("OVERLAY MARK tramo=1 ts=100000000000");lift_profile_mark(100000);
 if(diagnostic){assert(!lift_off_bench_active());assert(!lift_capture_exit_active());puts("PASS_DIAG_EXCLUDED");return 0;}
 assert(lift_off_bench_active());lift_profile_mark(100001); /* no second admission */
 for(elapsed=0;elapsed<=100000;elapsed+=1000){
  if(elapsed%5000==0)assert(lift_profile_sample(100000+elapsed,0));
  lift_off_bench_poll(100000+elapsed);
  char text[128];lift_off_bench_text(text,sizeof text,100000+elapsed);printf("HUD menu=0 %s\n",text);
  assert(!lift_capture_exit_poll(100000+elapsed));
  if(elapsed<100000)assert(!finalized);
 }
 assert(finalized==1);assert(lift_capture_exit_closed());assert(!!lift_capture_exit_error()==fail);
 /* Simulated renderer acknowledgement; actual HUD/image is supplied by E3. */
 unsigned revision=lift_capture_exit_revision();char text[128];lift_off_bench_text(text,sizeof text,200000);printf("FINAL_HUD %s\n",text);
 lift_capture_exit_presented_revision(200000,revision);
 if(!strcmp(argv[1],"stale")){
  assert(!lift_capture_exit_error());
  lift_capture_io_report("bank_late_close",EIO);
  assert(lift_capture_exit_revision()!=revision);
  assert(!lift_capture_exit_poll(202000));
  lift_capture_exit_presented_revision(202000,revision);
  assert(!lift_capture_exit_poll(204000));
  revision=lift_capture_exit_revision();
  lift_off_bench_text(text,sizeof text,200000);assert(strstr(text,"ERROR"));
  printf("REDRAW_ERROR revision=%u old_ack_rejected=1 text=%s\n",revision,text);
  lift_capture_exit_presented_revision(200000,revision);
 }
 assert(!lift_capture_exit_poll(201999));assert(lift_capture_exit_poll(202000));
 printf("DIR=%s\nLAUNCHER_CALLBACK\n",lift_session_directory());return 0;
}


