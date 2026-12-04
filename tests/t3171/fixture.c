#include "capture_exit.h"
#include <assert.h>
#include <stdio.h>
#include <errno.h>
#include <fcntl.h>
#include <unistd.h>
static FILE *owned[3];
static void close_owned(unsigned i){int fd=fileno(owned[i]);assert(!fclose(owned[i]));errno=0;assert(fcntl(fd,F_GETFD)==-1 && errno==EBADF);owned[i]=0;}
static unsigned open_files,epilogue_step;
static void lift_rumble_shutdown(void){assert(!open_files);assert(epilogue_step++==0);}
static void mark(const char*x){(void)x;}
static void lift_trace_tail_flush(void){assert(epilogue_step==1);}
static void lift_sampler_stop(void){assert(epilogue_step++==1);}
static void lift_vc_bridge_stop(void){assert(epilogue_step++==2);assert(!open_files);}
static void lift_profile_final(void){assert(epilogue_step++==3);}
static void lift_session_end(void){assert(epilogue_step++==4);}
static void lift_log_flush(void){assert(epilogue_step++==5);}
#include "normal_epilogue.inc"
int main(void){
 for(int fail=0;fail<2;fail++){
  CaptureExit s={0};open_files=3;epilogue_step=0;
  for(unsigned i=0;i<3;i++){owned[i]=tmpfile();assert(owned[i]);assert(fputs("pending capture",owned[i])>=0);}
  assert(!capture_exit_poll(&s,0,1,0,0,0));
  assert(!capture_exit_poll(&s,10000,0,0,fail?28:0,1));assert(!s.finished);
  close_owned(0);open_files=2;assert(!capture_exit_poll(&s,10001,0,0,0,0));
  close_owned(1);open_files=1;assert(!capture_exit_poll(&s,10002,0,0,fail?5:0,1));
  close_owned(2);open_files=0;assert(!capture_exit_poll(&s,10003,0,1,0,0));assert(s.finished&&!s.shown);
  /* The render fixture verifies that the final cause is the displayed cause. */
  int displayed_cause=s.cause;assert(displayed_cause==(fail?28:0));
  assert(!capture_exit_poll(&s,10004,0,1,0,1));assert(s.shown);
  assert(!capture_exit_poll(&s,12003,0,1,0,1));
  assert(capture_exit_poll(&s,12004,0,1,0,1));assert(s.cause==(fail?28:0));
  assert(normal_epilogue()==0);assert(epilogue_step==6);
  puts(fail?"WRITE_FAILURE_CAUSE_VISIBLE_CLOSED_BEFORE_RETURN_PASS":"PENDING_SUCCESS_VISIBLE_CLOSED_BEFORE_RETURN_PASS");
 }
 CaptureExit off={0};assert(!capture_exit_poll(&off,99999,0,1,0,1));assert(!off.requested);puts("NO_AUTOMATIC_REQUEST_PASS");return 0;
}
