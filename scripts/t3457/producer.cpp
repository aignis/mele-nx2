#include "lift_capture_context.h"
#include "lift_overlay.h"
#include "lift_session.h"
#include "lift_capture_exit.h"
#include "lift_off_bench.h"
#include "lift_joint_capture.h"
#include "lift_vc_profile.h"
#include "lift_frame_accounting.h"
#include "t3318_clock.h"
#include "t2736_hooks.h"
#include "t3018_profile.h"
#include "t3147_capture.h"
#include <cassert>
#include <cstdlib>
#include <cstdio>
#include <cstring>
#include <fstream>
#include <filesystem>
#include <thread>
#include <unistd.h>
#include <sys/syscall.h>
#include <sys/stat.h>
#include <atomic>
#include <time.h>
extern "C" int __wrap_clock_gettime(clockid_t id,struct timespec* t){static std::atomic<unsigned long long> tick{1000000};auto v=tick.fetch_add(10000);if(id==CLOCK_THREAD_CPUTIME_ID)v/=4;t->tv_sec=v/1000000000;t->tv_nsec=v%1000000000;return 0;}
#include <future>
#include <functional>
#include <condition_variable>
#include <mutex>
struct Worker {std::mutex m;std::condition_variable cv;std::function<void()> job;bool stop=false;std::thread t;Worker():t([this]{std::unique_lock l(m);for(;;){cv.wait(l,[&]{return stop||bool(job);});if(stop)return;auto f=std::move(job);job={};l.unlock();f();l.lock();}}){}~Worker(){{std::lock_guard l(m);stop=true;}cv.notify_one();t.join();}void run(std::function<void()> f){std::promise<void> done;auto future=done.get_future();{std::lock_guard l(m);job=[&]{f();done.set_value();};}cv.notify_one();future.get();}};
static Worker* frame_cp;
extern "C" void bank_counts(unsigned*,unsigned*,unsigned*,unsigned*);
extern "C" const char* lift_r0v3_status_text();
static unsigned final_count;
static void hud(uint64_t ms){
 char text[768]={};assert(lift_overlay_capture_lines(text,sizeof text,ms*1000000));assert(*text);
 FILE*f=fopen("hud-progress.log","a");assert(f);fprintf(f,"ms=%llu phase=%u status=%s\n",(unsigned long long)ms,lift_capture_phase(),text);fclose(f);
 const char*cp=lift_r0v3_status_text();assert(cp&&*cp);
}

extern "C" void lift_session_close_files();
extern "C" void lift_capture_exit_finalize(){++final_count;lift_session_end();lift_session_close_files();}
extern "C" int lift_diag_enabled(){return 0;}
extern "C" void bank_publish(unsigned);
extern "C" void bank_present_start();
extern "C" void bank_joint_publish();
extern "C" uint64_t bank_image_sequence();
extern "C" void lift_profile_integration_register();
extern "C" void lift_profile_mark(uint64_t);
extern "C" int lift_threads_main_absolute(LiftMainAbsolute*p){static uint64_t ticks=10;*p={7,ticks,1000000000,ticks*100,0};ticks+=10;return 1;}

extern "C" int lift_threads_frame_main(LiftFrameThread*p,int){auto c=lift_clock_read(false);*p={c.handle,c.tid,1,c.cpu,c.frequency,c.before,c.after,-1,0,int(c.rc)};return c.rc?-1:1;}
extern "C" int lift_threads_frame_all(LiftFrameThread*p,size_t cap){int rc=lift_threads_frame_main(p,0);if(rc<1||!frame_cp)return rc;assert(cap>=2);frame_cp->run([&]{auto c=lift_clock_read(false);p[1]={c.handle,c.tid,1,c.cpu,c.frequency,c.before,c.after,-2,2,int(c.rc),0,2};});return 2;}
extern "C" int lift_threads_frame_one(uint32_t,int32_t,int32_t,uint64_t,LiftFrameThread*p){return lift_threads_frame_main(p,0);}
static void count(unsigned want_e,unsigned want_s,unsigned want_f,unsigned want_o){unsigned e,s,f,o;bank_counts(&e,&s,&f,&o);assert(e==want_e&&s==want_s&&f==want_f&&o==want_o);}
static void event(unsigned kind,uint64_t ticket=0,uint64_t task=0){R0V3Event e{};e.kind=kind;if(kind==RV_FRAME)bank_joint_publish();e.ticket=ticket;e.task=task;lift_r0v3_event(&e,nullptr,0);}
int main(int argc,char**argv){
 auto root=std::filesystem::current_path().string()+"/runs";
 const char* build=getenv("T3457_BUILD"); const char* run=getenv("T3457_RUN"); assert(build&&run&&strlen(build)==32&&strlen(run)==32);
 char half[17]={};memcpy(half,run,16);uint64_t hi=strtoull(half,nullptr,16),lo=strtoull(run+16,nullptr,16);
 assert(lift_session_reserve(root.c_str(),build,hi,lo));
 char telemetry[512];assert(lift_session_path(telemetry,sizeof telemetry,"t8-telemetry.log"));assert(lift_session_attach_path(telemetry));
 assert(!chdir(lift_session_directory()));printf("DIR=runs/%s/%s\n",build,run);
 lift_profile_integration_register();
 char markline[128];lift_overlay_format_mark(markline,sizeof markline,1,1000000000);lift_session_log_line(markline);lift_profile_mark(1000);
 std::filesystem::create_directories("sdmc:/switch");std::ofstream("sdmc:/switch/me1-r0v3.cfg")<<"3\n";
 assert(lift_capture_mark_prepare(1,1000000000));assert(!lift_capture_mark_prepare(2,2000000000));lift_capture_mark_commit();lift_capture_mark_commit();
 for(unsigned elapsed=0;elapsed<=100000;elapsed+=5000){bank_publish(elapsed);assert(lift_profile_sample(1000+elapsed,0));}
 count(11,1,0,1);assert(!lift_capture_image_arm(999));uint64_t mark=0;assert(!lift_capture_image_claim(&mark));
 lift_r0v3_admit(99,1);assert(!lift_r0v3_ticket_capture());lift_off_bench_poll(100999);assert(lift_capture_phase()==LIFT_CAPTURE_OFF);hud(100999);
 bool arm_negative=strcmp(argv[1],"complete")&&strcmp(argv[1],"consumed-success")&&strcmp(argv[1],"missing-C3");
 if(!strcmp(argv[1],"reject"))std::filesystem::remove("sdmc:/switch/me1-r0v3.cfg");
 if(!strcmp(argv[1],"invalid-config"))std::ofstream("sdmc:/switch/me1-r0v3.cfg")<<"3";
 if(!strcmp(argv[1],"bad-mode"))std::ofstream("sdmc:/switch/me1-r0v3.cfg")<<"2\n";
 bool early=!strcmp(argv[1],"early"),missing=!strcmp(argv[1],"missing-C3"),drain=!strcmp(argv[1],"drain-timeout");
 if(early){lift_off_bench_finish(100999);lift_capture_sequence_abort(100999,"premature_user_exit");}
 else if(!strcmp(argv[1],"transition-timeout")){lift_off_bench_poll(101000);lift_off_bench_poll(111000);assert(lift_capture_exit_error());}
 else{
  lift_off_bench_poll(101000);assert(lift_capture_phase()==LIFT_CAPTURE_TRANSITION);assert(!lift_capture_image_claim(&mark));
  lift_off_bench_poll(101001);assert(lift_capture_phase()==LIFT_CAPTURE_JOINT);
  bank_present_start();hud(101001);LiftCaptureArm a{};assert(lift_capture_cp_arm_snapshot(&a));assert(a.state==LIFT_ARM_REQUESTED&&a.generation==lift_capture_reserved_generation()&&a.admitted==0);
  if(!strcmp(argv[1],"consumed-success")){
   assert(!unlink("sdmc:/switch/me1-r0v3.cfg"));assert(!mkfifo("sdmc:/switch/me1-r0v3.cfg",0600));
   std::thread presentation([]{lift_r0v3_poll_capture();});
   for(unsigned i=0;i<2000;++i){assert(lift_capture_cp_arm_snapshot(&a));if(a.state==LIFT_ARM_CONSUMED)break;std::this_thread::sleep_for(std::chrono::milliseconds(1));}
   assert(a.state==LIFT_ARM_CONSUMED&&!a.admitted);std::ofstream("sdmc:/switch/me1-r0v3.cfg")<<"3\n";presentation.join();assert(!unlink("sdmc:/switch/me1-r0v3.cfg"));std::ofstream("sdmc:/switch/me1-r0v3.cfg")<<"3\n";
  }else if(strcmp(argv[1],"unconsumed-timeout"))lift_r0v3_poll_capture();
  assert(lift_capture_cp_arm_snapshot(&a));
  if(!strcmp(argv[1],"reject")||!strcmp(argv[1],"bad-mode")||!strcmp(argv[1],"invalid-config")){assert(a.state==LIFT_ARM_REJECTED&&a.error);lift_off_bench_poll(101002);assert(!strcmp(lift_capture_phase_reason(),"arm_rejected"));}
  else if(arm_negative){assert(a.state==(!strcmp(argv[1],"unconsumed-timeout")?LIFT_ARM_REQUESTED:LIFT_ARM_ACCEPTED));assert(!a.admitted);lift_off_bench_poll(131001);assert(!strcmp(lift_capture_phase_reason(),!strcmp(argv[1],"unconsumed-timeout")?"arm_request_not_consumed_timeout":"joint_no_admission_timeout"));}
  else{hud(101002);assert(a.state==LIFT_ARM_ACCEPTED&&a.config=='3'&&a.mode==6&&!a.error&&!a.admitted);
  // Old sample belongs to an earlier generation and must be discarded.
  R0CpuSample stale{};stale.flags=1;stale.generation=0;stale.ticket=99;
  Worker cp;frame_cp=&cp;
  for(uint64_t t=101;t<=103;++t){
   lift_r0v3_admit(t,1);assert(lift_capture_cp_arm_snapshot(&a)&&a.admitted==t-100);lift_r0v3_request_capture();assert(lift_capture_cp_arm_snapshot(&a)&&a.admitted==t-100&&a.state==LIFT_ARM_ACCEPTED);r0s_stop(&stale);assert(lift_r0v3_ticket_allowed(t));lift_joint_admit(t);
   hud(101002);lift_joint_present_begin(1,t);lift_joint_wait(t);
   if(t==101)event(RV_FRAME); // C0
   auto wait=lf_enter(LF_TICKET);
   cp.run([&]{event(RV_BIND,t,t+1000);T3018::Enter(t,t+1000);{T3018::Packet p(0,0xc0001000);}});
   if(t<103)event(RV_FRAME); // C1,C2 cross a live CP segment
   cp.run([&]{T3018::Leave();event(RV_CP_DONE,t);});lf_leave(wait);
   if(!drain||t!=103)lift_joint_present_end(1,t,1);
  }
  assert(lift_capture_cp_status()==0);assert(!lift_capture_image_claim(&mark));
  if(missing){lift_off_bench_poll(131001);assert(lift_capture_exit_error());}
  else{event(RV_FRAME);}
  }
 }
 for(unsigned i=0;i<2000&&!lift_capture_image_claim(&mark);++i)std::this_thread::sleep_for(std::chrono::milliseconds(1));assert(mark==1000000000);
 assert(!lift_capture_exit_closed());unsigned char pixels[4]={1,2,3,255};assert(lift_capture_image_save(pixels,1,1,0,mark,102000000000ull,bank_image_sequence()));
 if(drain){assert(!lift_capture_exit_closed());lift_off_bench_poll(101002);lift_off_bench_poll(111003);assert(lift_capture_phase()==LIFT_CAPTURE_FAILED);lift_joint_present_end(1,103,1);}
 for(unsigned i=0;i<2000&&!lift_capture_exit_closed();++i)std::this_thread::sleep_for(std::chrono::milliseconds(1));
 count(11,11,11,0);assert(lift_capture_exit_closed());assert(!!lift_capture_exit_error()==(arm_negative||missing));
 if(!arm_negative&&!missing)lift_off_bench_poll(101003);
 lift_off_bench_poll(132000);hud(132000);lift_r0v3_stop();
 LiftCaptureArm retained{};assert(lift_capture_cp_arm_snapshot(&retained));assert(retained.generation==lift_capture_reserved_generation());assert(retained.admitted==(arm_negative?0:3));assert(!lift_capture_exit_poll(132000));assert(final_count==1);lift_capture_exit_presented(132000);assert(lift_capture_exit_poll(134000)&&lift_capture_exit_poll(134001)&&final_count==1);
 FILE*life=fopen("lifecycle.json","w");assert(life);fprintf(life,"{\"result_presented\":true,\"auto_exit\":true,\"closed\":%s,\"error\":%d,\"finalized\":%u}\n",lift_capture_exit_closed()?"true":"false",lift_capture_exit_error(),final_count);fclose(life);
 FILE*f=fopen("counters.json","w");fprintf(f,"{\"expected\":11,\"started\":11,\"finished\":11,\"opened\":0,\"finalize\":%u,\"error\":%d}\n",final_count,lift_capture_exit_error());fclose(f);puts("PASS real producer: expected=11 started=11 finished=11 opened=0 finalize=1");
}


