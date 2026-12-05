#include <cassert>

#include "t8_frame_profile.h"
#include "lift_2c0.h"
extern "C" {
void bank_publish(unsigned elapsed){static uint64_t id=0,host=0;static unsigned steps=0;while(steps<=elapsed/5000){for(unsigned n=0;n<13;++n){bool success=n!=12,blank=n==10||n==11;LiftVcProfile p{};p.frames=success?1:0;if(success&&!blank)++host;++id;assert(T8::Profile::snapshots.PublishOutcome(p,1,id,1,1,id,blank,success,host));}++steps;}}
int lift_vc_presentation_snapshot(LiftVcPresentationSnapshot*p){return T8::Profile::snapshots.ReadPresentation(*p);}
int lift_vc_profile_snapshot(LiftVcProfile*p){return T8::Profile::snapshots.Read(*p);}
int lift_vc_profile_error_snapshot(LiftVcProfileError*p){*p={};return 0;}
void lift_vc_bridge_profile_snapshot(LiftVcBridgeProfile*p){*p={};}
int lift_vc_shutdown_snapshot(LiftVcShutdownStatus*p){*p={};return 0;}
void lift_vc_shutdown_set_fatal_sink(LiftVcShutdownFatalSink,void*){}
void lift_2c0_set_fatal_sink(Lift2c0FatalSink,void*){}
void lift_2c0_snapshot(Lift2c0Snapshot*p){*p={};}
void lift_vc_gpu_hash_metrics(uint64_t*p){for(int i=0;i<5;i++)p[i]=0;}
}

#include "t3333_present_cuts.h"
#include "t3059_present.h"
extern "C" void pf_switch_stop(){}
extern "C" void pf_switch_failure(){}
extern "C" void lift_vkpc_format(char*p,size_t n){snprintf(p,n,"clk_cpu_mhz=998 clk_gpu_mhz=1007 clk_emc_mhz=3200");}
extern "C" int lift_threads_sample_cpu(char*p,size_t n,int){return snprintf(p,n,"cpu_main_ms=1000 cpu_cp_ms=500");}
extern "C" int lift_capture_present_trace_adopt(){std::lock_guard g(T3059::mutex);T3059::capture_tracked=true;return lift_capture_io_adopt(T3059::file);}
extern "C" void lift_vc_present_close(){{std::lock_guard g(T3059::mutex);if(T3059::file)T3333::Write(T3059::file);}T3059::Close();}
extern "C" int lift_vc_present_snapshot(LiftVcPresentSnapshot*p){if(!p)return 0;T3333::Observe();return T8::Profile::snapshots.ReadPresent(*p);}
extern "C" uint64_t bank_image_sequence(){LiftVcPresentationSnapshot p{};T8::Profile::snapshots.ReadPresentation(p);return p.host_sequence;}
extern "C" void bank_joint_publish(){
 static uint64_t trace_id;LiftVcPresentationSnapshot p{};T8::Profile::snapshots.ReadPresentation(p);
 LiftVcProfile f{};f.frames=1;++trace_id;
 assert(T8::Profile::snapshots.PublishOutcome(f,2,trace_id,1,1,p.last_sequence+1,false,true,p.host_sequence+1));
}
extern "C" void bank_present_start(){T3059::Start("present-waits.jsonl");T3059::Mark();}
