#define _GNU_SOURCE
#include <assert.h>
#include <stdio.h>
#include <stdlib.h>
#include <errno.h>
#include <fcntl.h>
#include <unistd.h>
#include <sys/stat.h>
#include <string.h>
static int reported=-1;static int mode, calls;static char trace[8192];static size_t used;
static int fake_open(const char *p,int flags,...){(void)p;(void)flags;calls++;if(mode==1){errno=EACCES;return -1;}return 42;}
static int fake_fsync(int fd){if(fd==42 && (mode==2 || mode==4)){errno=mode==4?0:ENOSPC;return -1;}errno=EBADF;return 0;}
static int fake_close(int fd){(void)fd;errno=EBADF;return -1;}
static ssize_t fake_write(int fd,const void *p,size_t n){if(fd==77){assert(used+n<sizeof(trace));memcpy(trace+used,p,n);used+=n;trace[used]=0;return n;}if(mode==3){errno=EPIPE;return -1;}return n;}
#define open fake_open
#define fsync fake_fsync
#define close fake_close
#define write fake_write
#include "../../runtime/switch/source/lift_session.c"
void lift_capture_io_report(const char *p,int e){(void)p;reported=e;}
int main(void){
 emergency_fd=77;
 telemetry_report("test_zero",0,1);assert(reported==0 && lift_telemetry_errno()==0);
 telemetry_report("test_nonzero",ENOSPC,1);assert(reported==ENOSPC && lift_telemetry_errno()==ENOSPC);
 mode=1;sync_dir("path");assert(errno==EACCES);assert(strstr(trace,"operation=dir.open result=-1 errno=13"));assert(!strstr(trace,"dir.fsync"));
 mode=2;used=0;sync_dir("path");assert(errno==ENOSPC);assert(strstr(trace,"operation=dir.fsync result=-1 errno=28"));
 mode=4;sync_dir("path");assert(errno==0);
 mode=2;assert(!session_path_line("path","RUN_END"));assert(errno==ENOSPC);
 mode=3;assert(!session_path_line("path","RUN_END"));assert(errno==EPIPE);
 mode=4;assert(!session_path_line("path","RUN_END"));assert(errno==0);
 mode=2;pf_fd=42;used=0;lift_pf_close(1);assert(errno==ENOSPC);assert(strstr(trace,"operation=profiler.partial result=-1 errno=28"));
 mode=4;pf_fd=42;lift_pf_close(1);assert(errno==0);
 puts("session injected open/fsync/write/close: PASS");return 0;
}
