#include "lift_trace_capture.h"
#include "lift_overlay.h"
#include "t2217_trace.h"
#include <cassert>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <cerrno>
#include <unistd.h>
static const char *root;
static bool fail_write,hold_seal,fail_metadata;
static unsigned sync_calls;
extern "C" int __real_fsync(int);
extern "C" int __wrap_fsync(int fd){if(fail_metadata && ++sync_calls==2){errno=EIO;return -1;}return __real_fsync(fd);}
extern "C" ssize_t __real_write(int,const void*,size_t);
extern "C" ssize_t __wrap_write(int fd,const void *p,size_t n){if(fail_write){fail_write=false;errno=ENOSPC;return -1;}return __real_write(fd,p,n);}
extern "C" const char *lift_session_build(){return "T2247-host";}
extern "C" const char *lift_session_run(){return "test-run";}
extern "C" int lift_session_path(char *out,size_t n,const char *name){int m=snprintf(out,n,"%s/%s",root,name);return m>0&&(size_t)m<n;}
extern "C" void lift_session_log_line(const char *s){puts(s);}
extern "C" int lift_session_failure(const char*,const char*,int64_t,uint64_t,int32_t,uint32_t){return 1;}
#if LIFT_RUNTIME_TRACE
extern "C" void lift_threads_trace_snapshot(){T2217::Emit(static_cast<T2217::Kind>(139),0,1);}
extern "C" void lift_threads_trace_snapshot_final(){lift_threads_trace_snapshot();}

#endif
extern "C" uint64_t t2217_trace_status(uint64_t *s,uint64_t n){if(n<11)return 0;uint64_t v[]={2,T2217_TRACE,64,T2217::Capacity,T2217::Attempts(),T2217::Lost(),T2217::Armed(),T2217::Consumed(),T2217::Reserved(),T2217::Inflight(),T2217::Sealed()};memcpy(s,v,sizeof v);if(hold_seal&&!T2217::Armed()){s[9]=1;s[10]=0;}return 11;}
extern "C" int t2217_trace_arm(){return T2217::Arm();}
extern "C" void t2217_trace_stop(){T2217::Stop();}
extern "C" int t2217_trace_read(uint64_t i,LiftRtEvent *e){T2217::Event v;if(!T2217::Read(i,v))return 0;memcpy(e,&v,64);return 1;}
int main(int argc,char **argv){
 assert(argc==3);root=argv[1];const char *mode=argv[2];char line[160];
 lift_trace_capture_step(100);assert(!T2217::Armed());assert(T2217::Attempts()==0);lift_trace_capture_line(line,sizeof line);assert(strstr(line,"OFF"));
 if(!strcmp(mode,"off")){lift_trace_capture_action();lift_trace_capture_step(200);assert(!T2217::Armed());return 0;}
 if(!strcmp(mode,"worker-fail")){lift_trace_capture_worker_failed();lift_trace_capture_line(line,sizeof line);assert(strstr(line,"ERROR"));lift_trace_capture_action();lift_trace_capture_step(200);assert(!T2217::Armed());return 0;}
 LiftOverlay ui;lift_overlay_init(&ui);ui.open=1;ui.submenu=1;ui.selected=11;lift_overlay_input(&ui,OVERLAY_A,1000000000);lift_trace_capture_step(1000000000);assert(T2217::Armed());lift_trace_capture_line(line,sizeof line);assert(strstr(line,"ON"));
 if(!strcmp(mode,"write-fail"))fail_write=true;
 if(!strcmp(mode,"metadata-fail"))fail_metadata=true;
 for(unsigned i=1;i<=1000;i++){
  for(unsigned j=0;j<32;j++)T2217::Emit(static_cast<T2217::Kind>(139),0,j);
  lift_trace_capture_step(1000000000ull+i*1000000ull);
 }
 if(!strcmp(mode,"timeout"))hold_seal=true;
 lift_trace_capture_step(61000000000ull);assert(!T2217::Armed());
 for(unsigned i=0;i<2200;i++)lift_trace_capture_step(61000000000ull+i*1000000ull);
 uint64_t before=T2217::Attempts();T2217::Emit(static_cast<T2217::Kind>(139));assert(T2217::Attempts()==before);
 lift_trace_capture_action();lift_trace_capture_step(65000000000ull);assert(!T2217::Armed());
 lift_trace_capture_line(line,sizeof line);assert(strstr(line,"OFF"));if(strcmp(mode,"normal"))assert(strstr(line,"ERROR"));else assert(strstr(line,"guardado"));puts(line);
}
