#include "lift_frame_accounting.h"
#include "t3187_ledger.h"
#include <cassert>
#include <cstdio>
#include <cstring>
#include <thread>
#include <atomic>
static uint64_t wall,cpu;static unsigned cut;static char path[1024];static std::thread::id main_id;static std::atomic<int> stage{},requested{};static std::mutex gate;
static LiftFrameThread Point(uint64_t h,uint64_t tid,int slot,uint64_t gen,uint64_t ticks,uint64_t now){return {h,tid,gen,ticks,1000000000,now,now,slot,0,0};}
extern "C" const char* lift_session_build(){return "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa";}
extern "C" const char* lift_session_run(){return "bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb";}
extern "C" int lift_session_path(char* p,size_t n,const char*){snprintf(p,n,"%s",path);return 1;}
extern "C" int lift_threads_frame_main(LiftFrameThread* p,int self){if(self&&std::this_thread::get_id()!=main_id)return 0;*p=Point(11,100,-1,1,cpu,wall);return 1;}
extern "C" int lift_threads_frame_one(uint32_t h,int32_t s,int32_t,uint64_t g,LiftFrameThread* p){*p=Point(h,h==42?200:300,s,g,h==42?60:0,h==42?80:65);return 1;}
extern "C" int lift_threads_frame_all(LiftFrameThread* p,size_t n){assert(n>=2);lift_threads_frame_main(p,0);p[1]=cut<2?Point(42,200,1,1,cut?40:0,wall):Point(43,300,2,2,15,wall);cut++;return 2;}
int main(int argc,char** argv){assert(argc==2);snprintf(path,sizeof path,"%s",argv[1]);main_id=std::this_thread::get_id();lift_frame_begin(99);
 std::thread worker([]{std::unique_lock held(gate);volatile unsigned long long work=0;for(unsigned i=0;i<100000;i++)work=work+i;stage=1;while(!requested)std::this_thread::yield();wall=50;cpu=4;lift_frame_cut(99,1);held.unlock();while(stage!=2)std::this_thread::yield();lift_frame_lifetime(1,1,1,42);stage=3;});while(stage!=1)std::this_thread::yield();
 lift_frame_cut(99,0);wall=10;cpu=2;auto ticket=lf_enter_detail(LF_TICKET,88);wall=20;cpu=4;auto lock=lf_enter(LF_LOCK);requested=1;std::unique_lock waited(gate);
 lift_frame_lifetime(0,2,2,43);wall=70;cpu=4;lf_leave(lock);waited.unlock();stage=2;while(stage!=3)std::this_thread::yield();worker.join();lift_frame_lifetime(2,1,1,42);wall=90;cpu=9;lf_leave(ticket);wall=100;cpu=12;lift_frame_cut(99,2);lift_frame_end();T3187::Ledger broken;auto point=Point(11,100,-1,1,0,0);broken.Enter(LF_LOCK,point);broken.Leave(999,point);assert(broken.broken);point.wall_end=1;assert(broken.Cut(point).errors);T3187::Ledger bounded;for(unsigned i=0;i<32;i++)assert(bounded.Enter(LF_LOCK,point));assert(!bounded.Enter(LF_LOCK,point)&&bounded.broken);
 puts("PASS two frames; nested lock crosses cut; concurrent worker executes and exits; another identity is born; no nested double sum");}
