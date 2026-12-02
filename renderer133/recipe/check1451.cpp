#include "terminal_gpu.h"
#include "t514_budget.h"
#include <cassert>
#include <thread>
#include <chrono>
namespace T198 { struct Sample {uint64_t live{},peak{},returned{},errors{};}; Sample Capture(){return {};}}
namespace T8::Diag { unsigned Get(int){return 0;} }
#define T8_DIAG_GC 0
extern "C" uint64_t lift_terminal_clock_ns(){return 1;}
extern "C" void lift_terminal_record(const char*,const void*,size_t){}
extern "C" size_t lift_terminal_gpu_snapshot(char* output,size_t capacity){
 if(T514::budget_lock.test_and_set(std::memory_order_acquire))
  return TerminalGPU::Unavailable(output,capacity);
 const auto b=T514::budget;
 T514::budget_lock.clear(std::memory_order_release);
 const auto m=T198::Capture();
 TerminalGPU::Values v{b.total_limit,b.host_visible_limit,b.total_committed,b.host_visible_committed,b.rejected,b.accounting_errors,m.live,m.peak,m.returned,m.errors,b.initialized,T8::Diag::Get(T8_DIAG_GC)};
 return TerminalGPU::Format(output,capacity,v);
}

int main(){
 char out[2048];uint32_t flags=2;assert(T514::Configure(1,&flags));
 // Same caller owns the admission lock: a blocking Capture would deadlock.
 {T514::BudgetLock lock;auto t=std::chrono::steady_clock::now();lift_terminal_gpu_snapshot(out,sizeof out);assert(std::chrono::steady_clock::now()-t<std::chrono::milliseconds(100));assert(strstr(out,"gpu_state=unavailable"));assert(!strstr(out,"total=") && !strstr(out,"driver_live="));}
 std::atomic<bool> held{},done{};
 std::thread owner([&]{T514::BudgetLock lock;held=true;while(!done.load())std::this_thread::yield();});
 while(!held.load())std::this_thread::yield();
 lift_terminal_gpu_snapshot(out,sizeof out);assert(strstr(out,"reason=budget_contended"));done=true;owner.join();
 std::atomic<bool> stop{};std::thread writer([&]{while(!stop){assert(T514::Reserve(123,0));T514::Release(123,0);}});
 unsigned valid=0,busy=0;
 for(int i=0;i<100000;++i){lift_terminal_gpu_snapshot(out,sizeof out);if(strstr(out,"gpu_state=unavailable")){++busy;continue;}++valid;assert(strstr(out,"gpu_valid=1"));assert(strstr(out,"total=0 host_visible=0") || strstr(out,"total=123 host_visible=123"));assert(strstr(out,"gc_mode=0"));}
 stop=true;writer.join();assert(valid);assert(T514::Capture().total_committed==0);
 {T514::BudgetLock lock;char small[32];assert(lift_terminal_gpu_snapshot(small,sizeof small)==31 && strstr(small,"truncated=1"));assert(lift_terminal_gpu_snapshot(nullptr,0)==0);}
 printf("PASS caller-held lock, other-thread lock, diag OFF, 100000 coherent attempts (%u valid, %u unavailable), truncation\n",valid,busy);
}
