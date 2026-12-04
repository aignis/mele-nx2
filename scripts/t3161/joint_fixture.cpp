#include "t3161_joint.h"
#include "t8_frame_profile.h"
#include "t2004_owned_submit.h"
#include <cassert>
#include <span>
#include <utility>
#include <cstring>
static char output[1024];static uint64_t wall=1000,cpu=100;static LiftMainAbsolute raw{7,100,1000000000,1000,0};
extern "C" int lift_session_path(char* p,size_t n,const char*){snprintf(p,n,"%s",output);return 1;}
extern "C" int lift_threads_main_absolute(LiftMainAbsolute* p){*p=raw;return p->rc==0;}
extern "C" int lift_vc_present_snapshot(LiftVcPresentSnapshot* p){return T8::Profile::snapshots.ReadPresent(*p);}
struct GPU {using CmdBuffer=std::pair<std::span<const uint32_t>,std::span<const uint32_t>>;uint64_t next{},done{};bool IsSubmitComplete(uint64_t t){return t<=done;}uint64_t SubmitOwnedGfx(const auto&,bool& p){p=true;return ++next;}bool WaitSubmitTicket(uint64_t t){wall+=100;done=t;return true;}};
static void Enqueue(T2004::Queue<GPU>& q,GPU& g){uint32_t word=0x80000000;LiftVcSpan d{};d.words=&word;d.dwords=1;bool fault=false;q.Enqueue(g,fault,&d,1,nullptr,0,T2004::CaptureCopy,T2004::ReleaseCopy,nullptr,[](auto,auto){return true;});}
static void Wait(T2004::Queue<GPU>& q,GPU& g){q.Wait(g,[](auto& gpu,uint64_t t){lift_joint_wait(t);return gpu.WaitSubmitTicket(t);});}
int main(int argc,char** argv){assert(argc==2);snprintf(output,sizeof output,"%s",argv[1]);
 T8::Profile::snapshots.PublishPresent(LiftVcProfile{1,100},1,1,1);
 lift_joint_begin(99);lift_joint_cut(99,0);
 T2004::Queue<GPU> q;GPU g;Enqueue(q,g);g.done=1;Enqueue(q,g); // A retired; admissions still A/B.
 lift_joint_present_begin(1,2);auto before=wall;Wait(q,g);assert(wall>before&&cpu==100);raw.wall_ns=2000;lift_joint_cut(99,1);T8::Profile::snapshots.PublishPresent(LiftVcProfile{1,100},1,2,1);lift_joint_present_end(1,2,1);
 Enqueue(q,g);Enqueue(q,g);lift_joint_present_begin(1,3);Wait(q,g);raw.ticks=150;raw.wall_ns=3000;lift_joint_cut(99,2);T8::Profile::snapshots.PublishPresent(LiftVcProfile{1,100},1,3,1);lift_joint_end();lift_joint_present_end(1,3,1);
 T3161::Cut a{},b{};a.capture=b.capture=1;a.cut=0;b.cut=1;a.main={7,100,1000,1000,0};b.main={7,100,1000,2000,0};uint64_t ticks=99,elapsed=0;assert(T3161::Delta(a,b,ticks,elapsed)&&ticks==0&&elapsed==1000);
 b.main.rc=1;assert(!T3161::Delta(a,b,ticks,elapsed));b.main.rc=0;b.main.handle=8;assert(!T3161::Delta(a,b,ticks,elapsed));b.main.handle=7;b.main.frequency=999;assert(!T3161::Delta(a,b,ticks,elapsed));b.main.frequency=1000;b.main.ticks=99;assert(!T3161::Delta(a,b,ticks,elapsed));b.main.ticks=100;b.cut=2;assert(!T3161::Delta(a,b,ticks,elapsed));
 T3161::Recorder overflow;overflow.Begin(8);for(unsigned i=0;i<257;++i)overflow.Admit(i+1);overflow.PresentBegin(1,1);for(unsigned i=0;i<257;++i)overflow.Wait(i+1);overflow.PresentEnd(1,1,1);assert(overflow.presents[0].admitted.count==256&&overflow.presents[0].admitted.overflow==1&&overflow.presents[0].waited.overflow==1);
 T3161::Recorder marked;marked.PresentBegin(1,9);marked.Begin(10);T3161::Cut cut{};cut.capture=10;marked.Frame(cut);assert(!marked.cuts[0].pending);marked.Wait(12);marked.PresentEnd(1,9,1);assert(marked.loss==2);
 puts("PASS C0/C1/C2: ticks 0/50 same handle; complete admission/wait lists; retired A retained; pending D; mark-inflight,error,handle,frequency,backwards,missing,overflow rejected");}
