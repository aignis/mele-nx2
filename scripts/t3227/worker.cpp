#include "lift_frame_accounting.h"
#include <thread>
#include <mutex>
#include <atomic>
#include <ctime>
#include <cassert>
using Mutex=std::mutex;
static void mutexLock(Mutex* p){p->lock();}static void mutexUnlock(Mutex* p){p->unlock();}
struct Thread{uint32_t handle;};static thread_local Thread thread_self{42};static Thread* threadGetSelf(){return &thread_self;}
#define __SWITCH__ 1
#define _Thread_local thread_local
#include "t3192_registry.h"
#undef __SWITCH__
static std::atomic<uint64_t> worker_ticks,worker_wall;
extern "C" uint64_t bank_wall(){timespec t;assert(!clock_gettime(CLOCK_MONOTONIC,&t));return uint64_t(t.tv_sec)*1000000000+t.tv_nsec;}
static void sample(){timespec t;assert(!clock_gettime(CLOCK_THREAD_CPUTIME_ID,&t));worker_ticks=uint64_t(t.tv_sec)*1000000000+t.tv_nsec;worker_wall=bank_wall();}
extern "C" int lift_threads_frame_one(uint32_t h,int32_t s,int32_t r,uint64_t g,LiftFrameThread* p){*p={h,42,g,worker_ticks.load(),1000000000,worker_wall.load(),worker_wall.load(),s,r,0,0};return 1;}
extern "C" void bank_worker_interval(){static unsigned count;if(count++>=2)return;std::atomic<int> stage{};std::thread t([&]{sample();lift_frame_aux_start(0);stage=1;while(stage!=2)std::this_thread::yield();volatile unsigned long long sum=0;for(unsigned i=0;i<100000;++i)sum=sum+i;sample();lift_frame_aux_end();});while(stage!=1)std::this_thread::yield();volatile unsigned long long sum=0;for(unsigned i=0;i<100000;++i)sum=sum+i;stage=2;t.join();lift_frame_aux_join(42,0);}
