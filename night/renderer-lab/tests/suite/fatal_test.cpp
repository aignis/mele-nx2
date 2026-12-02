#include "renderer_lab_impl.h"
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
 if(mode=="interrupted" && call==3)::_exit(77);
 if((mode=="concurrent" || mode=="concurrent_abort" || mode=="concurrent_oom" || mode=="timeout") && call==3) {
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
extern "C" void __assert_func(const char*,int,const char*,const char*);
void assert_fail_impl();
#define VKAPI_ATTR
#define VKAPI_CALL
using VkResult=int;using VkDevice=int;using VkDeviceMemory=uint64_t;
struct VkAllocationCallbacks {};
struct VkMemoryAllocateInfo {uint64_t allocationSize;unsigned memoryTypeIndex;};
constexpr int VK_SUCCESS=0,VK_ERROR_OUT_OF_DEVICE_MEMORY=-2;
constexpr uint64_t VK_NULL_HANDLE=0;
namespace T514 {
inline bool admit=true;inline std::atomic<uint64_t> committed{};
inline constexpr uint64_t Limit=4096;
bool Reserve(uint64_t n){if(!admit)return false;committed+=n;return true;}
void Release(uint64_t n){committed-=n;}
}
namespace T881 {void Observe(uint64_t,unsigned,int,bool,uint64_t){}}
static unsigned driver_calls;
static int allocate_real(int,const VkMemoryAllocateInfo*,const VkAllocationCallbacks*,uint64_t*) {return -2;}
static void t537_allocate(uint64_t,unsigned,int,uint64_t) {}
static void record(const char*,const char*,bool) {}
#include "allocate_trace_body.h"
int main(int argc,char** argv) {
 assert(argc==3); RendererLabV1Snapshot lab{};assert(renderer_lab_v1_snapshot(&lab,sizeof(lab))==0 && lab.active_options==0);assert(renderer_lab_v1_request(T1745_TEST_QUIET)==0);assert(!RendererLabV1::Quiet());RendererLabV1::ApplyAtIdleBoundary();assert(RendererLabV1::Quiet()==bool(T1745_TEST_QUIET));mode=argv[1];std::string path=argv[2];setenv("CHAIN_TEST_PATH",argv[2],1);
 Blackbox116::Start(path.c_str());binary_fd=Blackbox116::fd;
 Journal115::fatal_fd=::open((path+".journal").c_str(),O_WRONLY|O_CREAT|O_TRUNC,0600);
 if(mode=="binaryfail"){::close(Blackbox116::fd);Blackbox116::fd=-1;}
 if(mode=="busy")Blackbox116::commands.slots[0].busy.test_and_set();
 if(mode=="statusfail"){::close(Blackbox116::status_fd);Blackbox116::status_fd=-1;}
 for(int i=0;i<32;i++) {
  Blackbox116::Dispatch d{};d.tick=i;Blackbox116::dispatches.Publish(d);
  Blackbox116::Event e{};Blackbox116::events.Publish(e);
  Blackbox116::CommandRow c{};Blackbox116::commands.Publish(c);
  Blackbox116::Observed(i,1);
 }
 auto diagnostics=[] {++callbacks;};
 using R=Blackbox116::DumpResult;
 if(mode=="abort")std::abort();
 if(mode=="assert")assert_fail_impl();
 if(mode=="assert_libc")__assert_func(__FILE__,__LINE__,__func__,"injected");
 if(mode=="oom" || mode=="oom_fatal" || mode=="oom_error" || mode=="oom_denied") {
  if(mode=="oom_error"){::close(Blackbox116::fd);Blackbox116::fd=-1;}
  if(mode=="oom_denied")T514::admit=false;
  VkMemoryAllocateInfo info{256,0};VkDeviceMemory memory=0;
  assert(allocate_trace(0,&info,nullptr,&memory)==-2 && T514::committed==0);
  assert(!VA1354::lost && Blackbox116::dump_state==Blackbox116::DumpState::Idle);
  ++returned; // Recovery is reached even after capture failure.
  if(mode=="oom_fatal")Blackbox116::Dump("assertion");
  assert(returned==1);
 } else if(mode=="concurrent" || mode=="concurrent_abort" || mode=="concurrent_oom" || mode=="timeout") {
  std::thread owner([&]{auto r=Blackbox116::Dump(mode=="concurrent_oom"?"reserve_minus2":"DeviceLost/submit",diagnostics,mode=="concurrent_oom");assert(r==R::Complete);if(mode=="concurrent_abort")std::abort();});
  {std::unique_lock lock(gate);cv.wait(lock,[]{return entered.load();});}
  std::thread follower([&]{auto r=Blackbox116::Dump("DeviceLost/wait",diagnostics);assert(r==(mode=="timeout"?R::Timeout:R::Complete));++returned;if(mode=="concurrent_abort")std::abort();});
  if(mode=="timeout")follower.join();
  else {std::this_thread::sleep_for(std::chrono::milliseconds(100));assert(returned==0);}
  {std::lock_guard lock(gate);released=true;}cv.notify_all();owner.join();
  if(follower.joinable())follower.join();
  assert(callbacks==(mode=="concurrent_oom"?2:1) && Blackbox116::dump_busy==1);
 } else if(mode=="reentrant") {
  assert(Blackbox116::Dump("DeviceLost/counter",[]{assert(Blackbox116::Dump("nested")==R::Reentrant);})==R::Complete);
 } else {
  const bool error=mode=="error" || mode=="zero" || mode=="fsync" || mode=="statusfail" || mode=="busy" || mode=="binaryfail";
  assert(Blackbox116::Dump("DeviceLost/counter",diagnostics)==(error?R::Error:R::Complete));
  assert(callbacks==1);
 }
 assert(Blackbox116::dump_state.load()!=Blackbox116::DumpState::Writing);
 return 0;
}
