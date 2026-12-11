#include <cassert>
#include <coroutine>
#include <string>
#include "t3018_profile.h"
#include "cpu_sample.cpp"
// Exact production coroutine macros are inserted by test.py.
MACROS
struct Task {
 struct promise_type {Task get_return_object(){return {std::coroutine_handle<promise_type>::from_promise(*this)};}std::suspend_always initial_suspend(){return {};}std::suspend_always final_suspend()noexcept{return {};}void return_void(){}void unhandled_exception(){abort();}std::suspend_always yield_value(int){return {};}};
 std::coroutine_handle<promise_type> handle;
 ~Task(){if(handle)handle.destroy();}
};
namespace T2736 {uint64_t Id(void* p){return uintptr_t(p);}}
const char* dcb_task_name="A";const char* ccb_task_name="child";
Task child(bool yield){T3018::Packet p(1,0xc0001000);if(yield){YIELD_CE()}co_return;}
Task parent(bool yield){T3018::Packet p(0,0xc0002000);auto c=child(yield);RESUME_CE(c);if(!c.handle.done()){RESUME_CE(c);}YIELD_GFX();co_return;}
uint64_t step{};unsigned fail_at{};
T3116::Point fake(){++step;return {step*10,step*20,1000000000,99,step==fail_at?123u:0u};}
void run(Task& t,uint64_t ticket){T3018::Leave();r0p_bind(uintptr_t(t.handle.address()),ticket);T3018::Enter(r0p_ticket(uintptr_t(t.handle.address())),uintptr_t(t.handle.address()));t.handle.resume();T3018::Leave();}
int main(int argc,char** argv){assert(argc==3);std::string mode=argv[2];T3116::injected=fake;
 if(mode=="failure_start")fail_at=2;if(mode=="failure_end")fail_at=3;
 r0p_begin(argv[1]);r0seg_begin(argv[1],mode!="off");
 if(mode=="nested"||mode=="nested_yield"||mode=="suspend"){
  auto a=parent(mode=="nested_yield"),b=parent(false);run(a,101);run(b,202);run(a,101);run(b,202);
 }else{
  T3018::Enter(mode=="unknown"?0:101,0xaaa);
  if(mode=="crossframe")r0seg_frame();
  if(mode=="cut_cp"){r0seg_frame();r0seg_frame();r0seg_frame();}
  if(mode!="cut_foreign")T3018::Leave();
 }
 r0seg_end();r0p_end();if(mode=="off")assert(step==0);
}
