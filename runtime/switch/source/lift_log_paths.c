/* SPDX-License-Identifier: MIT
 * Link boundary for inherited renderer objects: only diagnostic output paths.
 * The emergency writer uses its preopened fd and never enters these wrappers. */
#include "lift_session.h"
#include <stdio.h>
#include <fcntl.h>
#include <stdarg.h>
#include <string.h>
#include <errno.h>
extern int __real_open(const char*,int,...);
extern FILE *__real_fopen(const char*,const char*);
extern FILE *__real_freopen(const char*,const char*,FILE*);
static int suffix(const char*s,const char*t){size_t a=strlen(s),b=strlen(t);return a>=b&&!strcmp(s+a-b,t);}
static const char *output_path(const char *path,int writing,char out[512]){
 if(!writing||!path||strncmp(path,"sdmc:/",6))return path;
 if(!strncmp(path,"sdmc:/me1/runs/",15))return path;
 if(!strncmp(path,"sdmc:/me1/ME1/",14)||!strncmp(path,"sdmc:/me1/t8-cache/",19))return path;
 const char *name=strrchr(path,'/');name=name?name+1:path;
 int diagnostic=suffix(name,".log")||suffix(name,".partial")||suffix(name,".probe")||!strcmp(name,"t8-gc-trace.bin")||
   (strstr(path,"/t8-")&&suffix(name,".json"));
 if(!diagnostic)return path;
 if(!lift_session_directory()){errno=EAGAIN;return NULL;}
 /* Preserve the path components of diagnostic subfolders to avoid basename
  * collisions, but keep ordinary log names easy to collect. */
 const char *tail=!strncmp(path,"sdmc:/me1/",10)?path+10:path+6;
 char flat[128];size_t n=strlen(tail);if(n>=sizeof flat){errno=ENAMETOOLONG;return NULL;}
 for(size_t i=0;i<=n;i++)flat[i]=tail[i]=='/'?'_':tail[i];
 return lift_session_path(out,512,flat)?out:NULL;
}
int __wrap_open(const char*path,int flags,...){
 int mode=0;if(flags&O_CREAT){va_list ap;va_start(ap,flags);mode=va_arg(ap,int);va_end(ap);}
 char buf[512];const char*p=output_path(path,(flags&O_ACCMODE)!=O_RDONLY,buf);if(!p)return -1;
 return __real_open(p,flags,mode);
}
FILE *__wrap_fopen(const char*path,const char*mode){char buf[512];const char*p=output_path(path,mode&&(strchr(mode,'w')||strchr(mode,'a')||strchr(mode,'+')),buf);return p?__real_fopen(p,mode):NULL;}
FILE *__wrap_freopen(const char*path,const char*mode,FILE*stream){char buf[512];const char*p=output_path(path,mode&&(strchr(mode,'w')||strchr(mode,'a')||strchr(mode,'+')),buf);return p?__real_freopen(p,mode,stream):NULL;}
#ifdef __SWITCH__
struct _reent;
extern int __real__open_r(struct _reent*,const char*,int,int);
int __wrap__open_r(struct _reent*r,const char*path,int flags,int mode){char buf[512];const char*p=output_path(path,(flags&O_ACCMODE)!=O_RDONLY,buf);return p?__real__open_r(r,p,flags,mode):-1;}
#endif

extern void __real_abort(void) __attribute__((noreturn));
void __wrap_abort(void){
 static unsigned entered;
 if(!__atomic_exchange_n(&entered,1,__ATOMIC_RELAXED))
  (void)lift_session_failure("abort","abort",INT64_MIN,0,-1,0);
 __real_abort();
}
