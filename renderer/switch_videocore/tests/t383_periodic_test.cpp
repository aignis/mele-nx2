// SPDX-License-Identifier: GPL-3.0-or-later
// Switch backend: python3 t377_build.py <integration-compiler-argv.json> <output-dir>
// g++ -std=c++20 -O2 -pthread -I../include t383_periodic_test.cpp -o /tmp/t383 && /tmp/t383
#include "t383_periodic_cache.h"
#include <atomic>
#include <cassert>
#include <iostream>
using namespace std::chrono_literals;
int main(){
 std::atomic<int> calls{},prepared{};
 std::mutex m;std::condition_variable cv;bool entered=false,release=false;
 T8::Cache::PeriodicWriter worker(10ms,[&]{++prepared;},[&]{
  std::unique_lock lock(m);entered=true;cv.notify_all();
  cv.wait(lock,[&]{return release;});++calls;
 });
 {std::unique_lock lock(m);assert(cv.wait_for(lock,2s,[&]{return entered;}));}
 std::atomic<bool> stopped{};
 std::thread stopper([&]{worker.Stop();stopped=true;});
 std::this_thread::sleep_for(20ms);assert(!stopped);
 {std::lock_guard lock(m);release=true;}cv.notify_all();stopper.join();
 assert(stopped && prepared==1 && calls==1);
 worker.Stop();std::this_thread::sleep_for(25ms);assert(calls==1);
 {T8::Cache::PeriodicWriter early(60s,[]{},[&]{++calls;});}
 assert(calls==1);
 std::cout<<"PASS trigger, in-flight join, idempotent stop, immediate 60s cancellation\n";
}
