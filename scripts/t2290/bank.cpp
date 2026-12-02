#include "lift_trace_capture.h"
#include "lift_overlay.h"
#include "t2217_trace.h"
#include <switch.h>
#include <atomic>
#include <thread>
#include <chrono>
#include <cassert>
#include <cstdio>
#include <cstring>
#include <unistd.h>
static const char *root;
extern "C" const char *lift_session_build(){return "T2290-bank";}
extern "C" const char *lift_session_run(){return "real-pthread";}
extern "C" int lift_session_path(char *out,size_t n,const char *name){int m=snprintf(out,n,"%s/%s",root,name);return m>0&&(size_t)m<n;}
extern "C" void lift_session_log_line(const char *s){puts(s);}
extern "C" int lift_session_failure(const char*,const char*,int64_t,uint64_t,int32_t,uint32_t){assert(false);return 1;}
static uint64_t now(){return std::chrono::duration_cast<std::chrono::nanoseconds>(std::chrono::steady_clock::now().time_since_epoch()).count();}
static void work(void *arg){Thread *t=(Thread*)arg;lift_rt_native_register(7);volatile unsigned long v=1;while(!__atomic_load_n(&t->stop,__ATOMIC_ACQUIRE))v=v*1664525+1013904223;}
static void make(Thread *t){assert(!threadCreate(t,work,t,0,16384,44,2));assert(!threadStart(t));}
static void close_thread(Thread *t,bool fail){assert(!threadWaitForExit(t));if(fail){backend_fail_close();assert(threadClose(t)!=0);lift_rt_native_snapshot();}assert(!threadClose(t));}
int main(int argc,char **argv){
 assert(argc==2 || argc==3);root=argv[1];char line[160];
 if(argc==3){for(unsigned i=0;i<260;i++){Thread t;make(&t);usleep(100);close_thread(&t,false);}
  assert(T2217::Arm());lift_rt_native_snapshot();T2217::Stop();T2217::Event event;bool overflow=false;
  for(uint64_t i=0;T2217::Read(i,event);i++)if(event.kind==LIFT_RT_UNTRACKED_NATIVE && event.value>0)overflow=true;
  assert(overflow && !backend_bad_queries());puts("PASS real260 creates/closes: capacity overflow explicit; no stale queries");return 0;
 }
 Thread first[2];for(auto &t:first)make(&t);
 lift_trace_capture_step(now());lift_rt_native_snapshot();assert(!T2217::Armed()&&T2217::Attempts()==0);
 LiftOverlay ui;lift_overlay_init(&ui);ui.open=1;ui.submenu=1;ui.selected=11;lift_overlay_input(&ui,OVERLAY_A,now());lift_trace_capture_step(now());assert(T2217::Armed());
 std::atomic<bool> done=false;
 std::thread snapshots([&]{while(!done){lift_rt_native_snapshot();usleep(3000);}});
 std::thread creator([&]{for(unsigned i=0;i<6;i++){Thread t;make(&t);usleep(7000);close_thread(&t,i==2);}done=true;});
 for(unsigned i=0;i<20;i++){lift_trace_capture_step(now());usleep(1000);}
 for(auto &t:first)close_thread(&t,false);
 creator.join();snapshots.join();assert(backend_cpu_reads()>0 && backend_bad_queries()==0);
 /* The real candidate controller enforces its complete 60-second window. */
 while(T2217::Armed()){lift_trace_capture_step(now());usleep(10000);}
 for(unsigned i=0;i<2000;i++){lift_trace_capture_step(now());lift_trace_capture_line(line,sizeof line);if(strstr(line,"guardado"))break;usleep(1000);}
 lift_trace_capture_line(line,sizeof line);assert(strstr(line,"guardado"));assert(T2217::Sealed()&&T2217::Lost()==0);
 auto before=T2217::Attempts();lift_rt_native_snapshot();assert(before==T2217::Attempts());
 lift_trace_capture_action();lift_trace_capture_step(now());assert(!T2217::Armed());
 printf("PASS candidate activation/capture/60s/Stop/export; real_cpu_reads=%u stale_queries=%u records=%llu\n",backend_cpu_reads(),backend_bad_queries(),(unsigned long long)T2217::Consumed());
}
