#define _GNU_SOURCE
#include "lift_session.h"
#include <assert.h>
#include <errno.h>
#include <fcntl.h>
#include <stdarg.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>
static const char *destination;
static int target_fd=-1,opens,syncs,fail_open,fail_write,fail_sync,busy,eintr_once=1;
int __real_open(const char*,int,...);
ssize_t __real_write(int,const void*,size_t);
int __real_fsync(int);
int __wrap_open(const char *p,int flags,...) {
 mode_t mode=0;if(flags&O_CREAT){va_list ap;va_start(ap,flags);mode=va_arg(ap,int);va_end(ap);}
 if(destination&&!strcmp(p,destination)) {opens++;if(fail_open){errno=EACCES;return -1;}}
 int fd=__real_open(p,flags,mode);if(destination&&!strcmp(p,destination))target_fd=fd;return fd;
}
ssize_t __wrap_write(int fd,const void *p,size_t n){if(fd==target_fd&&fail_write){errno=EIO;return -1;}if(fd==target_fd){if(eintr_once){eintr_once=0;errno=EINTR;return -1;}if(n>7)n=7;}return __real_write(fd,p,n);}
int __wrap_fsync(int fd){if(fd==target_fd){syncs++;if(fail_sync){errno=ENOSPC;return -1;}}return __real_fsync(fd);}
static int source(char *p,size_t cap,void *ctx){(void)ctx;return busy?LIFT_PROFILE_BUSY:snprintf(p,cap,"snapshot\r\nvalue");}
static char *read_all(const char *p){FILE *f=fopen(p,"r");assert(f);fseek(f,0,SEEK_END);long n=ftell(f);rewind(f);char *s=calloc(1,n+1);assert(s);assert(fread(s,1,n,f)==(size_t)n);fclose(f);return s;}
int main(int argc,char **argv){
 char dir[]="/tmp/me1-telemetry-XXXXXX";assert(mkdtemp(dir));char partial[128],telemetry[128],upstream[128];
 snprintf(partial,sizeof partial,"%s/session.partial",dir);snprintf(telemetry,sizeof telemetry,"%s/t8-telemetry.log",dir);snprintf(upstream,sizeof upstream,"%s/t8-upstream.log",dir);
 FILE *f=fopen(upstream,"w");assert(f);fputs("SPDLOG_ONLY\n",f);fclose(f);destination=telemetry;
 assert(lift_session_start(partial,"0123456789abcdef0123456789abcdef",1,2));
 int fault=argc>1;fail_open=fault&&!strcmp(argv[1],"open");
 int attached=lift_session_attach_path(telemetry);assert(attached==!fail_open);lift_profile_register(source,0);
 fail_write=fault&&!strcmp(argv[1],"write");fail_sync=fault&&!strcmp(argv[1],"fsync");
 if(fault){assert(!lift_profile_sample(1,0));assert(lift_profile_write_failed());assert(lift_telemetry_errno()!=0);}
 else {
  for(int i=1;i<=3;i++)assert(lift_profile_sample((uint64_t)i*5000,0));
  busy=1;assert(lift_profile_sample(20000,0));busy=0;
  assert(lift_session_append_audio("LIFT_AUDIO_STATS\n",17,0));assert(lift_profile_sample(25000,1));
  assert(opens==1&&syncs>=7);assert(!lift_profile_write_failed());
 }
 fail_write=fail_sync=0;lift_session_end();
 char *u=read_all(upstream);assert(!strcmp(u,"SPDLOG_ONLY\n"));free(u);
 char *state=read_all(partial);if(fault)assert(strstr(state,"TELEMETRY_ERROR")&&strstr(state,"errno="));free(state);
 if(!fail_open){char *s=read_all(telemetry);assert(strstr(s,"RUN_BEGIN build="));assert(strstr(s,"RUN_END build="));if(!fault){assert(strstr(s,"seq=4")&&strstr(s,"snapshot_busy=1")&&strstr(s,"snapshot  value"));}free(s);unlink(telemetry);}
 unlink(partial);unlink(upstream);rmdir(dir);puts(fault?"TELEMETRY_FAULT_PASS":"TELEMETRY_PREOPEN_FSYNC_BUSY_INDEPENDENCE_PASS");
}
