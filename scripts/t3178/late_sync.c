#include "lift_capture_exit.h"
#include <assert.h>
#include <fcntl.h>
#include <unistd.h>
#include <errno.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
static int telemetry_fd=-1,partial_fd=-1,fatal_fd=-1,emergency_fd=-1,session_log_fd=-1,g_sd_fd=-1;
static FILE *g_overlay_log;
static int fail_sync_fd=-1;
int __real_fsync(int);
int __wrap_fsync(int fd){if(fd==fail_sync_fd){errno=EIO;return -1;}return __real_fsync(fd);}
static void lift_log_flush(void){}static void flush_lock(void){}static void flush_unlock(void){}static void ring_lock(void){}static void ring_unlock(void){}
#include "shutdown.inc"
int main(int argc,char**argv){
 assert(argc==2);int earlier=atoi(argv[1]);assert(lift_capture_exit_begin(1));
 char path[]="/tmp/t3176-stream-XXXXXX";int tmp=mkstemp(path);assert(tmp>=0);close(tmp);unlink(path);
 FILE* stream=lift_capture_io_open(path,"wx");assert(stream);fputs("capture complete",stream);assert(lift_capture_io_close(stream)==0);unlink(path);
 assert(lift_capture_exit_closed());assert(lift_capture_exit_error()==0);
 if(earlier)lift_capture_io_report("earlier_write",ENOSPC);
 unsigned old_revision=lift_capture_exit_revision();lift_capture_exit_presented_revision(100,old_revision);assert(lift_capture_exit_poll(2100));
 int fds[6];for(int i=0;i<6;i++){FILE*f=tmpfile();assert(f);fds[i]=dup(fileno(f));assert(fds[i]>=0);fclose(f);}
 telemetry_fd=fds[0];partial_fd=fds[1];fatal_fd=fds[2];emergency_fd=fds[3];session_log_fd=g_sd_fd=fds[4];g_overlay_log=fdopen(fds[5],"w");assert(g_overlay_log);fputs("last HUD result",g_overlay_log);
 fail_sync_fd=fds[3];lift_overlay_shutdown();lift_log_close();lift_session_close_files();
 for(int i=0;i<6;i++){errno=0;assert(fcntl(fds[i],F_GETFD)==-1&&errno==EBADF);}
 assert(!g_overlay_log&&g_sd_fd==-1&&session_log_fd==-1);
 assert(lift_capture_exit_error()==(earlier?ENOSPC:EIO));
 assert(!strcmp(lift_capture_exit_error_stage(),earlier?"earlier_write":"session_emergency_close"));
 assert(strstr(lift_capture_exit_text(),"ERROR"));assert(lift_capture_exit_closed());
 if(!earlier){
  assert(!lift_capture_exit_poll(2100));
  lift_capture_exit_presented_revision(2200,old_revision);assert(!lift_capture_exit_poll(99999));
  lift_capture_exit_presented_revision(2200,lift_capture_exit_revision());
  assert(!lift_capture_exit_poll(4199));assert(lift_capture_exit_poll(4200));
 }else{assert(lift_capture_exit_revision()==old_revision);assert(lift_capture_exit_poll(2100));}
 lift_overlay_shutdown();lift_log_close();lift_session_close_files();
 printf("PASS six_fds_closed=1 late_sync=EIO retained_errno=%d stage=%s closed=1 stale_frame_rejected=1 updated_result_dwell_2s=1 first_cause_retained=1\n",lift_capture_exit_error(),lift_capture_exit_error_stage());return 0;
}
