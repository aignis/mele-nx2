#include "va1354.h"
#include "journal115.h"
#include <algorithm>
#include <condition_variable>
#include <mutex>
#include <cassert>
#include <string>
#include <csignal>
#include <cstdlib>
#include <sys/stat.h>
static std::string mode;
static std::atomic<int> binary_fd{-1}, writes{}, callbacks{}, entered{}, returned{};
static std::mutex gate;
static std::condition_variable cv;
static bool released=false;
static ssize_t TestWrite(int fd,const void* p,size_t n) {
 if(fd!=binary_fd)return ::write(fd,p,n);
 auto call=++writes;
 if((mode=="concurrent" || mode=="concurrent_abort" || mode=="timeout") && call==3) {
  entered=1;cv.notify_all();std::unique_lock lock(gate);cv.wait(lock,[]{return released;});
 }
 if(mode=="partial")n=std::min(n,size_t(7));
 if(mode=="eintr" && call%2==1){errno=EINTR;return -1;}
 if(mode=="error" && call==5){errno=ENOSPC;return -1;}
 if(mode=="zero" && call==5)return 0;
 return ::write(fd,p,n);
}
static int TestSync(int fd) {
 if(mode=="fsync" && fd==binary_fd){errno=EIO;return -1;}
 return ::fsync(fd);
}
#define write TestWrite
#define fsync TestSync
#include "blackbox116.h"
#undef write
#undef fsync
int main(int argc,char** argv) {
 assert(argc==3);mode=argv[1];std::string path=argv[2];
 Blackbox116::Start(path.c_str());binary_fd=Blackbox116::fd;
 Journal115::fatal_fd=::open((path+".journal").c_str(),O_WRONLY|O_CREAT|O_TRUNC,0600);
 if(mode=="statusfail"){::close(Blackbox116::status_fd);Blackbox116::status_fd=-1;}
 for(int i=0;i<32;i++) {
  Blackbox116::Dispatch d{};d.tick=i;Blackbox116::dispatches.Publish(d);
  Blackbox116::Event e{};Blackbox116::events.Publish(e);
  Blackbox116::CommandRow c{};Blackbox116::commands.Publish(c);
  Blackbox116::Observed(i,1);
 }
 auto diagnostics=[] {++callbacks;};
 using R=Blackbox116::DumpResult;
 if(mode=="concurrent" || mode=="concurrent_abort" || mode=="timeout") {
  std::thread owner([&]{auto r=Blackbox116::Dump("DeviceLost/submit",diagnostics);assert(r==R::Complete);if(mode=="concurrent_abort")std::abort();});
  {std::unique_lock lock(gate);cv.wait(lock,[]{return entered.load();});}
  std::thread follower([&]{auto r=Blackbox116::Dump("DeviceLost/wait",diagnostics);assert(r==(mode=="timeout"?R::Timeout:R::Complete));++returned;if(mode=="concurrent_abort")std::abort();});
  if(mode=="timeout")follower.join();
  else {std::this_thread::sleep_for(std::chrono::milliseconds(100));assert(returned==0);}
  {std::lock_guard lock(gate);released=true;}cv.notify_all();owner.join();
  if(follower.joinable())follower.join();
  assert(callbacks==1 && Blackbox116::dump_busy==1);
 } else if(mode=="reentrant") {
  assert(Blackbox116::Dump("DeviceLost/counter",[]{assert(Blackbox116::Dump("nested")==R::Reentrant);})==R::Complete);
 } else {
  const bool error=mode=="error" || mode=="zero" || mode=="fsync" || mode=="statusfail";
  assert(Blackbox116::Dump("DeviceLost/counter",diagnostics)==(error?R::Error:R::Complete));
  assert(callbacks==1);
 }
 assert(Blackbox116::dump_state.load()!=Blackbox116::DumpState::Writing);
 return 0;
}
