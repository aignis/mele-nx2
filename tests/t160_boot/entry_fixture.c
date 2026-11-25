/* Run the SDK-compiled production main through session setup to nxlinkStdio.
 * Horizon services after that seam are deliberately not simulated. */
#define main t149_unused_main
#include "fixture_debug.c"
#undef main
#include <errno.h>
#include <sys/syscall.h>
_Thread_local unsigned lift_sync_depth;
_Thread_local const LiftMutex *lift_sync_stack[16];
static const char *fault;
__attribute__((constructor)) static void setup(void) {
 numbers[0]=0x11;numbers[1]=0x22;
 fault=getenv("T160_FAULT");if(!fault)fault="";
}
static int partial(int fd){
 char link[80],path[512];snprintf(link,sizeof link,"/proc/self/fd/%d",fd);
 ssize_t n=readlink(link,path,sizeof path-1);if(n<0)return 0;path[n]=0;
 return strstr(path,"session.partial")!=NULL;
}
extern int __real_atexit(void (*)(void));
int __wrap_atexit(void (*fn)(void)) {
 if(!strcmp(fault,"atexit")){errno=ENOMEM;return -1;}
 return __real_atexit(fn);
}
extern ssize_t __real_write(int,const void*,size_t);
ssize_t __wrap_write(int fd,const void *data,size_t n){
 if(!strcmp(fault,"write-all")||(!strcmp(fault,"write")&&partial(fd))){errno=ENOSPC;return -1;}
 return __real_write(fd,data,n);
}
extern int __real_fsync(int);
int __wrap_fsync(int fd){
 if(!strcmp(fault,"fsync")&&partial(fd)){errno=EIO;return -1;}
 return __real_fsync(fd);
}
extern int __real_close(int);
int __wrap_close(int fd){
 int fail=!strcmp(fault,"close")&&partial(fd);int rc=__real_close(fd);
 if(fail){errno=EIO;return -1;}return rc;
}

#include <stdarg.h>
extern int __real_open(const char *,int,...);
int test_real_open(const char *path,int flags,...){
 if(getenv("T166_EXCLUSIVE") && partial_fd>=0 && strstr(path,"session.partial") && !(flags&O_EXCL)) {
  errno=EIO;return -1; /* model the second writer rejected on the physical 15 */
 }
 int mode=0;if(flags&O_CREAT){va_list ap;va_start(ap,flags);mode=va_arg(ap,int);va_end(ap);}
 if(!strcmp(fault,"open")&&strstr(path,"session.partial")&&!(flags&O_EXCL)){errno=EACCES;return -1;}
 return __real_open(path,flags,mode);
}
int __wrap_snprintf(char *out,size_t cap,const char *fmt,...){
 if(!strcmp(fault,"format")&&!strcmp(fmt,"%s build=%s run=%s\n")){errno=EILSEQ;return -1;}
 va_list ap;va_start(ap,fmt);int n=vsnprintf(out,cap,fmt,ap);va_end(ap);return n;
}
void unexpected_platform(void){_Exit(90);}
/* Production main reaches this only after lift_log_open_sd returns and
 * main.session.ready has been emitted through the independent sink. */
Result nxlinkStdio(void){
 assert(!*fault);assert(session_active);assert(lift_session_directory());
 assert(strstr(session_path,lift_session_directory())==session_path);
 assert(!strcmp(session_build,LIFT_BUILD_ID));
 assert(!strcmp(session_run,strrchr(session_dir,'/')+1));
 assert(lift_session_mark("NORMAL_MAIN_AFTER_RUN_BEGIN"));
 puts(session_dir);fflush(stdout);lift_session_end();_Exit(0);
}
