#include <cassert>
#include <atomic>
#include <thread>
#include <chrono>
#include <cstdio>
#include "../../runtime/switch/source/lift_t633_queue.h"
std::atomic<bool> entered{},release_writer{};unsigned writes;
int sink(const char* p,size_t n){entered=true;while(!release_writer.load())std::this_thread::yield();assert(n==3 && !memcmp(p,"ok\n",3));++writes;return 1;}
int main(){assert(lift_t633_enqueue("ok\n",3));std::thread writer([]{lift_t633_drain(sink);});while(!entered.load())std::this_thread::yield();auto t=std::chrono::steady_clock::now();for(int i=0;i<100000;i++)lift_t633_enqueue("ok\n",3);auto us=std::chrono::duration_cast<std::chrono::microseconds>(std::chrono::steady_clock::now()-t).count();assert(us<1000000);assert(t633_queue.head==4);assert(t633_queue.dropped==99997);release_writer=true;writer.join();lift_t633_drain(sink);assert(writes==4);assert(lift_t633_enqueue("ok\n",3));lift_t633_drain(sink);assert(writes==5);for(unsigned i=5;i<256;i++){assert(lift_t633_enqueue("ok\n",3));lift_t633_drain(sink);}assert(!lift_t633_enqueue("ok\n",3));assert(t633_queue.accepted==256);printf("PASS session cap 256 blocked writer producer_us=%ld dropped=%llu capacity=131072 batches=4 drain=5\n",us,t633_queue.dropped);}
