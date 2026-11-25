/* SPDX-License-Identifier: MIT */
#pragma once
#include "lift_generation_pause.h"
#include <cerrno>
#include <stdexcept>
#include <condition_variable>
#include <deque>
#include <exception>
#include <functional>
#include <future>
#include <mutex>
#include <thread>
namespace T8 {
struct PauseDownloadResult {int error{};LiftPauseReport pause{};};
/* A job owns its context exclusively until its future is ready. Its body must
 * finish recording all copies (and their holds) before returning. One dedicated
 * OS worker requests the generation, waits for acknowledgements, records work,
 * waits for all deferred holds to retire, and resumes. Queue/callback progress
 * must never rely on a guest/HLE pump. Service locks cannot cross these waits. */
class GenerationDownloadExecutor {
 struct Job {std::function<void(uint64_t)> body;uint64_t timeout;std::promise<PauseDownloadResult> result;};
 std::mutex mutex;std::condition_variable changed;std::deque<Job> jobs;bool stopping{};std::thread worker;
 void run(){
  for(;;){Job job;
   {std::unique_lock lock(mutex);changed.wait(lock,[&]{return stopping||!jobs.empty();});if(jobs.empty()&&stopping)return;job=std::move(jobs.front());jobs.pop_front();}
   PauseDownloadResult result;const uint64_t generation=lift_pause_request();
   if(!generation){result.error=EBUSY;job.result.set_value(result);continue;}
   result.error=lift_pause_wait(generation,job.timeout,&result.pause);
   if(result.error){LiftPauseReport finished;lift_pause_cancel(generation,&finished);result.pause.resume_ns=finished.resume_ns;result.pause.pause_ns=finished.pause_ns;result.pause.cancelled=1;job.result.set_value(result);continue;}
   std::exception_ptr error;
   try{job.body(generation);}catch(...){error=std::current_exception();}
   result.error=lift_pause_wait_retired(generation,UINT64_MAX,&result.pause);
   if(!result.error)result.error=error?lift_pause_cancel(generation,&result.pause):lift_pause_resume(generation,&result.pause);
   if(error)job.result.set_exception(error);else job.result.set_value(result);
  }
 }
public:
 GenerationDownloadExecutor():worker([this]{run();}){}
 ~GenerationDownloadExecutor(){{std::lock_guard lock(mutex);stopping=true;}changed.notify_one();worker.join();}
 GenerationDownloadExecutor(const GenerationDownloadExecutor&)=delete;
 std::future<PauseDownloadResult> Submit(std::function<void(uint64_t)> body,uint64_t timeout_ns){
  Job job{std::move(body),timeout_ns,{}};auto future=job.result.get_future();
  {std::lock_guard lock(mutex);if(stopping)throw std::runtime_error("download executor stopped");jobs.emplace_back(std::move(job));}changed.notify_one();return future;
 }
};
class GenerationPendingCopy {
 uint64_t generation;bool held=true;
public:
 explicit GenerationPendingCopy(uint64_t g):generation(g){if(!lift_pause_copy_hold(g))throw std::runtime_error("deferred copy before acknowledgement");}
 void Retire(){if(held){lift_pause_copy_drop(generation);held=false;}}
 ~GenerationPendingCopy(){Retire();}
 GenerationPendingCopy(const GenerationPendingCopy&)=delete;
};
class GenerationCopyGuard {
 uint64_t generation;
public:
 explicit GenerationCopyGuard(uint64_t g):generation(g){if(!lift_pause_copy_begin(g))throw std::runtime_error("copy before generation acknowledgement");}
 ~GenerationCopyGuard(){lift_pause_copy_end(generation);}
 GenerationCopyGuard(const GenerationCopyGuard&)=delete;
};
class GuestIdleWait {
 unsigned active;
public:
 explicit GuestIdleWait(const char*why):active(lift_pause_idle_begin(why)){}
 ~GuestIdleWait(){lift_pause_idle_end(active);}
 GuestIdleWait(const GuestIdleWait&)=delete;
};
}
