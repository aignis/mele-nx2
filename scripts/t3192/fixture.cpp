#include "lift_frame_accounting.h"
#include <cassert>
#include <cstdio>
#include <cstring>
#include <mutex>
#include <thread>
#include <atomic>
static uint64_t wall,cpu;static int fault;static char path[1024];static std::thread::id main_id;
using Mutex=std::mutex;static void mutexLock(Mutex* m){m->lock();}static void mutexUnlock(Mutex* m){m->unlock();}
struct Thread{uint32_t handle;};static thread_local Thread self{11};static Thread* threadGetSelf(){return &self;}
#define __SWITCH__ 1
#define _Thread_local thread_local
#include "t3192_registry.h"
#undef __SWITCH__
static int wait_result,closes;static int threadWaitForExit(Thread* t){lift_frame_aux_join(t->handle,wait_result);return wait_result;}static int threadClose(Thread*){closes++;return 0;}
#include "t3192_join.h"
static LiftFrameThread Point(uint32_t h,int slot,int role,uint64_t gen){return {h,h+100,gen,h==11?cpu:wall,1000000000,wall,wall,slot,role,0,lift_frame_aux_class(h)};}
extern "C" const char* lift_session_build(){return "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa";}
extern "C" const char* lift_session_run(){return "bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb";}
extern "C" int lift_session_path(char* p,size_t n,const char*){snprintf(p,n,"%s",path);return 1;}
extern "C" int lift_threads_frame_main(LiftFrameThread* p,int own){if(own&&std::this_thread::get_id()!=main_id)return 0;*p=Point(11,-1,0,1);if(fault){p->rc=77;return -1;}return 1;}
extern "C" int lift_threads_frame_one(uint32_t h,int32_t s,int32_t r,uint64_t g,LiftFrameThread* p){*p=Point(h,s,r,g);return 1;}
extern "C" int lift_threads_frame_all(LiftFrameThread* p,size_t n){lift_threads_frame_main(p,0);int extra=lift_frame_aux_snapshot(p+1,n-1);return extra<0?extra:extra+1;}
int main(int argc,char** argv){assert(argc==3);main_id=std::this_thread::get_id();snprintf(path,sizeof path,"%s",argv[1]);const char* mode=argv[2];lift_frame_begin(99);lift_frame_cut(99,0);wall=10;cpu=2;
 if(!strcmp(mode,"ticks")){fault=1;assert(lf_enter(LF_LOCK)==0);fault=0;}
 else if(!strcmp(mode,"depth")){for(int i=0;i<32;i++)assert(lf_enter(LF_LOCK));assert(!lf_enter(LF_LOCK));}
 else if(!strcmp(mode,"join")){Thread t{42};wait_result=55;assert(lift_frame_join_os(&t,1,7)==55);assert(t.handle==42&&closes==0);wait_result=0;assert(!lift_frame_join_os(&t,1,7)&&closes==1);}
 else if(!strcmp(mode,"lifetime")){std::thread t([]{self.handle=42;lift_frame_aux_start(0);wall=20;lift_frame_aux_end();});t.join();LiftFrameThread points[64];assert(lift_frame_aux_snapshot(points,64)==1);auto gen=points[0].generation;lift_frame_aux_join(42,88);assert(lift_frame_aux_snapshot(points,64)==1&&points[0].generation==gen);wall=30;lift_frame_aux_join(42,0);assert(!lift_frame_aux_snapshot(points,64));}
 else if(!strcmp(mode,"guest_lifetime")){lift_frame_lifetime(0,7,9,47);wall=20;lift_frame_lifetime(1,7,9,47);wall=30;Thread t{47};assert(!lift_frame_join_os(&t,7,9));}
 else if(!strcmp(mode,"diagnostic")){self.handle=43;lift_frame_aux_start(1);LiftFrameThread points[64];assert(lift_frame_aux_snapshot(points,64)==1&&points[0].diagnostic==1);lift_frame_aux_end();wall=30;lift_frame_aux_join(43,0);self.handle=11;}
 else assert(false);
 wall=50;cpu=4;lift_frame_cut(99,1);wall=100;cpu=8;lift_frame_cut(99,2);wall=150;cpu=12;lift_frame_cut(99,3);lift_frame_end();puts("PASS T3192 fault/lifecycle case");}
