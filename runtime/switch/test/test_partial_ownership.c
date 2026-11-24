#define _GNU_SOURCE
#include <assert.h>
#include <stdatomic.h>
#include <pthread.h>
#include <sched.h>
#include <stdarg.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>
#include "lift_session.c"
static const char *partial_path;
static atomic_int live=-1,opens,rejected,marks,errors;
static int fail_end;
int __real_open(const char*,int,...);
int __real_close(int);
ssize_t __real_write(int,const void*,size_t);
int __wrap_open(const char *p,int flags,...){mode_t mode=0;if(flags&O_CREAT){va_list ap;va_start(ap,flags);mode=va_arg(ap,int);va_end(ap);}if(partial_path&&!strcmp(p,partial_path)&&atomic_load(&live)>=0){atomic_fetch_add(&rejected,1);errno=EBUSY;return -1;}int fd=__real_open(p,flags,mode);if(fd>=0&&partial_path&&!strcmp(p,partial_path)){atomic_store(&live,fd);atomic_fetch_add(&opens,1);}return fd;}
int __wrap_close(int fd){int rc=__real_close(fd);if(fd==atomic_load(&live))atomic_store(&live,-1);return rc;}
ssize_t __wrap_write(int fd,const void *p,size_t n){if(fd==telemetry_fd){errno=EIO;return -1;}if(fd==partial_fd){if(fail_end&&n>=7&&!memcmp(p,"RUN_END",7)){errno=EIO;return -1;}if(n>3)n=3;sched_yield();}return __real_write(fd,p,n);}
static void *marker(void *arg){long id=(long)arg;for(int i=0;i<100;i++){char tag[60];snprintf(tag,sizeof tag,"MARK worker=%ld i=%d",id,i);if(lift_session_partial_mark(partial_path,tag))atomic_fetch_add(&marks,1);}return 0;}
static void *failure(void *arg){(void)arg;for(int i=0;i<10;i++){(void)lift_session_append_profile("sample\n",7,0);atomic_fetch_add(&errors,1);}return 0;}
static char *read_all(const char *p){FILE *f=fopen(p,"r");assert(f);fseek(f,0,SEEK_END);long n=ftell(f);rewind(f);char *s=calloc(1,n+1);assert(s);assert(fread(s,1,n,f)==(size_t)n);fclose(f);return s;}
int main(int argc,char **argv){(void)argv;char dir[]="/tmp/partial-owner-XXXXXX";assert(mkdtemp(dir));char p[128],f[128];snprintf(p,sizeof p,"%s/session.partial",dir);snprintf(f,sizeof f,"%s/fatal.log",dir);partial_path=p;
 assert(lift_session_partial_mark(p,"EARLY"));assert(atomic_load(&opens)==1);assert(open(p,O_WRONLY|O_APPEND)==-1&&errno==EBUSY);
 assert(lift_session_start(p,"0123456789abcdef0123456789abcdef",1,2));assert(lift_session_attach_fatal(f));
 if(argc>1){fail_end=1;lift_session_end();assert(lift_session_partial_errno()==EIO);char *s=read_all(f);assert(strstr(s,"SESSION_ERROR build=")&&strstr(s,"stage=partial_end errno="));free(s);}
 else {
  pthread_t t[5];for(long i=0;i<4;i++)assert(!pthread_create(&t[i],0,marker,(void*)i));assert(!pthread_create(&t[4],0,failure,0));
  while(atomic_load(&marks)<10||atomic_load(&errors)<2){sched_yield();}
  lift_session_end();for(int i=0;i<5;i++)pthread_join(t[i],0);
  char *s=read_all(p);assert(strstr(s,"TELEMETRY_ERROR build=")&&strstr(s,"RUN_BEGIN build=")&&strstr(s,"RUN_END build="));
  char *end=strstr(s,"RUN_END build=");assert(strchr(end,'\n')[1]==0);
  char begin[150],finish[150],error[220];
  snprintf(begin,sizeof begin,"RUN_BEGIN build=%s run=%s",session_build,session_run);
  snprintf(finish,sizeof finish,"RUN_END build=%s run=%s",session_build,session_run);
  snprintf(error,sizeof error,"TELEMETRY_ERROR build=%s run=%s tick=0 stage=destination errno=%d",session_build,session_run,ENOENT);
  int begins=0,ends=0;char *save=0;
  for(char *l=strtok_r(s,"\n",&save);l;l=strtok_r(0,"\n",&save)) {
   if(!strcmp(l,begin)){begins++;continue;}if(!strcmp(l,finish)){ends++;continue;}
   if(!strcmp(l,"EARLY")||!strcmp(l,error))continue;
   long worker;int index,n=0;assert(sscanf(l,"MARK worker=%ld i=%d%n",&worker,&index,&n)==2 && l[n]==0 && worker>=0 && worker<4 && index>=0 && index<100);
  }
  assert(begins==1&&ends==1);free(s);
 }
 assert(!lift_session_partial_mark(p,"AFTER_END"));assert(atomic_load(&opens)==1&&atomic_load(&rejected)==1);
 unlink(p);unlink(f);rmdir(dir);puts("PARTIAL_SINGLE_DESCRIPTOR_SERIALIZATION_END_STATUS_PASS");
}
