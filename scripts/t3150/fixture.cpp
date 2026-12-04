#include "t3059_present.h"
#include "t8_frame_profile.h"
#include <cassert>
#include <thread>
#include <condition_variable>
static uint64_t ticks;static uint64_t Clock(){return ++ticks;}
static void Sample(const char* label,uint64_t id,uint64_t frames,uint64_t state){LiftVcPresentSnapshot s{};T8::Profile::snapshots.ReadPresent(s);assert(s.present_id==id && s.profile.frames==frames && s.state==state);printf("%s generation=%llu present_id=%llu frames=%llu state=%llu F_ns=%llu\n",label,(unsigned long long)s.generation,(unsigned long long)s.present_id,(unsigned long long)s.profile.frames,(unsigned long long)s.state,(unsigned long long)s.profile.F_ns);}
static void Commit(T3059::Frame f){f.stage=5;auto i=T3059::End(f,0);T8::Profile::snapshots.PublishPresent(LiftVcProfile{1,100},i.generation,i.id,i.state);}
int main(int argc,char** argv){assert(argc==2);Sample("unpublished-reject",0,0,0);T3059::Start(argv[1]);T3059::Mark();Commit(T3059::Begin(Clock));Sample("N",1,1,1);
 auto f=T3059::Begin(Clock);Sample("order1",1,1,1);
 // The prepared delta is private until End and PublishPresent complete.
 LiftVcProfile delta{1,100};f.stage=5;auto identity=T3059::End(f,0);Sample("pause-after-End-before-publication",1,1,1);
 T8::Profile::snapshots.PublishPresent(delta,identity.generation,identity.id,identity.state);Sample("order2",2,2,1);
 auto interrupted=T3059::Begin(Clock);(void)interrupted;Sample("interrupted-before-publication",2,2,1);
 T8::Profile::snapshots.PublishPresent(delta,identity.generation,4,1);Sample("gap-reject",4,3,8);
 T8::Profile::snapshots.PublishPresent(delta,identity.generation+1,1,1);Sample("new-generation-endpoint",1,4,1);
 T8::Profile::snapshots.PublishPresent(delta,identity.generation+1,2,4);Sample("loss-reject",2,5,4);
 T8::Profile::snapshots.PublishPresent(delta,identity.generation+1,3,1);Sample("loss-sticky-reject",3,6,8);
 T8::Profile::Snapshots missing;missing.PublishPresent(delta,9,2,1);LiftVcPresentSnapshot rejected{};assert(!missing.ReadPresent(rejected)&&rejected.state==8);
 puts("PASS coherent snapshots; interval requires same generation,state=1,delta-ID=delta-frames plus #834");}
