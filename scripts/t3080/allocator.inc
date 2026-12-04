#include "t2004_owned_submit.h"
#include <coroutine>
#include <mutex>
#include <condition_variable>
#include <queue>
#include <utility>
using u64=uint64_t;
struct Gpu {
 using CmdBuffer=std::pair<std::span<const uint32_t>,std::span<const uint32_t>>;
 struct Task {
  struct promise_type {u64 completion_ticket{};Task get_return_object(){return {std::coroutine_handle<promise_type>::from_promise(*this)};}std::suspend_always initial_suspend()noexcept{return {};}std::suspend_always final_suspend()noexcept{return {};}void return_void(){}void unhandled_exception(){std::terminate();}};
  using Handle=std::coroutine_handle<promise_type>;Handle h;Handle Detach(){return std::exchange(h,{});}~Task(){if(h)h.destroy();}
 };
 struct Queue {std::mutex m_access;std::queue<Task::Handle> submits;};
 Queue mapped_queues[1];static constexpr unsigned GfxQueueId=0;std::mutex submit_mutex;std::condition_variable submit_cv;
 u64 cp_submit_requested=100;unsigned num_submits{};
 Task ProcessGraphics(std::span<const uint32_t>,std::span<const uint32_t>){co_return;}
 Task ProcessSubmitDone(){co_return;}
 u64 SubmitOwnedGfx(std::span<const CmdBuffer>,bool&);
 bool IsSubmitComplete(u64){return false;}bool WaitSubmitTicket(u64){return false;}
 ~Gpu(){auto& q=mapped_queues[0].submits;while(!q.empty()){q.front().destroy();q.pop();}}
};
