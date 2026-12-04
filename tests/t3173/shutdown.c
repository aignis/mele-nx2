#include "lift_capture_exit.h"
#include <assert.h>
#include <fcntl.h>
#include <unistd.h>
#include <errno.h>
#include <stdio.h>
static int telemetry_fd=-1,partial_fd=-1,fatal_fd=-1,emergency_fd=-1,session_log_fd=-1,g_sd_fd=-1;
static FILE *g_overlay_log;
static void lift_log_flush(void){}static void flush_lock(void){}static void flush_unlock(void){}static void ring_lock(void){}static void ring_unlock(void){}
#include "shutdown.inc"
int main(int argc,char **argv){
 assert(argc==2);int fail=argv[1][0]-'0';{
 assert(lift_capture_exit_begin(1));
 int fd[6];for(int i=0;i<6;i++){FILE*f=tmpfile();assert(f);fd[i]=dup(fileno(f));assert(fd[i]>=0);fclose(f);}
 if(fail){close(fd[3]);fd[3]=open("/dev/full",O_WRONLY);assert(fd[3]>=0);}
 telemetry_fd=fd[0];partial_fd=fd[1];fatal_fd=fd[2];emergency_fd=fd[3];session_log_fd=g_sd_fd=fd[4];g_overlay_log=fdopen(fd[5],"w");assert(g_overlay_log);fputs("last HUD result",g_overlay_log);
 if(fail==2)lift_capture_io_report("earlier_write",ENOSPC);
 lift_overlay_shutdown();lift_log_close();lift_session_close_files();
 assert(!g_overlay_log&&session_log_fd==-1&&g_sd_fd==-1);
 for(int i=0;i<6;i++){errno=0;assert(fcntl(fd[i],F_GETFD)==-1&&errno==EBADF);}
 lift_overlay_shutdown();lift_log_close();lift_session_close_files();
 if(fail==2)assert(lift_capture_exit_error()==ENOSPC);
 else if(fail==1)assert(lift_capture_exit_error()==EINVAL);

 }
 puts("REAL_EPILOGUE_CLOSERS_ALL_SIX_FDS_CLOSED_ALIASES_INVALID_FIRST_ERROR_PRESERVED_PASS");return 0;
}
