#include "switch.h"
#include "lift_frame_accounting.h"
#include "guest_context.h"
#include "lift_2c0.h"
#include <stdio.h>
#include <stdlib.h>
#include <assert.h>
#include <string.h>
#include <pthread.h>
#include <stdatomic.h>
#include <sys/mman.h>
extern void me1_threads_init(uint64_t);extern int me1_native_main_start(void);extern int me1_thread_create(uint64_t,uint64_t);extern int me1_thread_launch(int);extern int me1_thread_join_value(int,uint64_t*);extern int me1_thread_detach(int);extern int me1_thread_count(void);extern void me1_thread_exit(uint64_t);
extern void shim_wait_done(uint32_t);extern int shim_fail_create,shim_fail_start,shim_fail_wait,shim_fail_query;
uint8_t *guest;static const char* mode;static _Atomic int release_worker,ready;static uint32_t alias;
uint32_t lift_2c0_role_handle(Lift2c0Role r){return r==LIFT_2C0_CP?alias:0;}
void lift_2c0_forget_handle(uint32_t h){(void)h;}
static void work(void){for(volatile unsigned i=0;i<100000;i++);}
uint64_t call_guest_thread(uint64_t fn,uint64_t base,uint64_t sp,uint64_t fs,uint64_t arg){(void)fn;(void)base;(void)sp;(void)fs;(void)arg;++ready;while(!release_worker)svcSleepThread(-1);work();if(!strcmp(mode,"guest-exit"))me1_thread_exit(42);return 42;}
void* recomp_lookup_guest(uint64_t p){return (void*)(uintptr_t)p;}
void ctx_switch(void*a,void*b){(void)a;(void)b;abort();}
void lift_guest_context_reset(LiftGuestContext*p){memset(p,0,sizeof*p);}void lift_guest_context_activate(LiftGuestContext*p){(void)p;}
const char* lift_session_build(void){return "11111111111111111111111111111111";}const char* lift_session_run(void){return "22222222222222222222222222222222";}
int lift_session_path(char*p,size_t n,const char*s){snprintf(p,n,"%s",s);return 1;}FILE* lift_capture_io_open(const char*p,const char*m){return fopen(p,m);}int lift_capture_io_close(FILE*f){return fclose(f);}void lift_capture_io_fail(const char*s,int e){(void)s;(void)e;}void lift_capture_io_report(const char*s,int e){(void)s;(void)e;}
static void* aux(void*p){(void)p;++ready;while(!release_worker)svcSleepThread(-1);work();if(!strcmp(mode,"pthread-exit"))pthread_exit(0);return 0;}
int main(int argc,char**argv){mode=argv[1];guest=mmap(0,3584ull*1024*1024,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_ANONYMOUS|MAP_NORESERVE,-1,0);assert(guest!=MAP_FAILED);threadGetSelf();me1_threads_init(0x2fef000);assert(!me1_native_main_start());lift_frame_begin(1000);lift_frame_cut(1000,0);
 if(!strncmp(mode,"aux",3)||!strcmp(mode,"pthread-exit")||!strcmp(mode,"overflow65")){
  int n=!strcmp(mode,"overflow65")?65:1;pthread_t ts[65];for(int i=0;i<n;i++)assert(!pthread_create(&ts[i],0,aux,0));while(ready!=n)svcSleepThread(-1);svcSleepThread(20000000);lift_frame_cut(1000,1);LiftFrameThread auxpoints[128];int an=lift_threads_frame_all(auxpoints,128);release_worker=1;if(!strcmp(mode,"aux-detached")){assert(an==2);assert(!pthread_detach(ts[0]));shim_wait_done(auxpoints[1].handle);}else for(int i=0;i<n;i++)pthread_join(ts[i],0);
 }else{
  int s=me1_thread_create(1,0);assert(s>=0);if(!strcmp(mode,"create-failed"))shim_fail_create=1;if(!strcmp(mode,"start-failed"))shim_fail_start=1;int rc=me1_thread_launch(s);
  if(rc){assert(!strcmp(mode,"create-failed")||!strcmp(mode,"start-failed"));svcSleepThread(20000000);lift_frame_cut(1000,1);}
  else{while(!ready)svcSleepThread(-1);if(!strcmp(mode,"detached"))assert(!me1_thread_detach(s));LiftFrameThread points[128];int n=lift_threads_frame_all(points,128);assert(n>=2);if(!strcmp(mode,"alias-CP"))alias=points[1].handle;svcSleepThread(20000000);if(!strcmp(mode,"query-failed"))shim_fail_query=1;lift_frame_cut(1000,1);shim_fail_query=0;release_worker=1;uint64_t value=0;
   if(!strcmp(mode,"join-failed")){shim_fail_wait=1;assert(me1_thread_join_value(s,&value));assert(!me1_thread_join_value(s,&value));}
   else if(strcmp(mode,"detached"))assert(!me1_thread_join_value(s,&value));
   else{shim_wait_done(points[1].handle);while(me1_thread_count()>0){int z=me1_thread_create(1,0);if(z>=0){assert(!me1_thread_launch(z));assert(!me1_thread_join_value(z,&value));break;}svcSleepThread(1000000);}}
  }
  if(!strcmp(mode,"reuse")||!strcmp(mode,"join-failed")){int z=me1_thread_create(1,0);assert(z>=0);assert(!me1_thread_launch(z));uint64_t v;assert(!me1_thread_join_value(z,&v));}
 }
 svcSleepThread(20000000);lift_frame_cut(1000,2);svcSleepThread(20000000);lift_frame_cut(1000,3);lift_frame_end();puts("PASS lifecycle OS adapter");}
void pf_event(unsigned k,uint64_t f,uintptr_t s){(void)k;(void)f;(void)s;}void lift_terminal_values(const char*e,uint64_t a,uint64_t b,uint64_t c,uint64_t d){(void)e;(void)a;(void)b;(void)c;(void)d;}void lift_2c0_bind(const char*n,int g){(void)n;if(g)svcSetThreadCoreMask(CUR_THREAD_HANDLE,0,1);}



