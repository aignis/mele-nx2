// SPDX-License-Identifier: GPL-3.0-or-later
#pragma once
#include <chrono>
#include <condition_variable>
#include <functional>
#include <mutex>
#include <thread>
namespace T8::Cache {
// The callback owns its data; Stop waits for any in-flight write before returning.
// Only the worker touches snapshot state. Render never takes this mutex.
class PeriodicWriter {
 std::mutex mutex;
 std::condition_variable wake;
 bool stop=false;
 std::thread worker;
public:
 template<class Prepare,class Save>
 PeriodicWriter(std::chrono::steady_clock::duration period,Prepare prepare,Save save)
  :worker([this,period,prepare,save]{
   prepare();
   std::unique_lock lock(mutex);
   while(!wake.wait_for(lock,period,[this]{return stop;})){
    lock.unlock();save();lock.lock();
   }
  }){}
 PeriodicWriter(const PeriodicWriter&)=delete;
 PeriodicWriter& operator=(const PeriodicWriter&)=delete;
 void Stop(){
  {std::lock_guard lock(mutex);stop=true;}
  wake.notify_all();
  if(worker.joinable())worker.join();
 }
 ~PeriodicWriter(){Stop();}
};
}
