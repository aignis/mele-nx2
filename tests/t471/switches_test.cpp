#include "t8_diag_switches.h"
#include "t8_frame_profile.h"
extern "C" {
#include "../../runtime/switch/source/lift_wait_profile.h"
}
extern "C" void lift_wait_snapshot(LiftWaitSample *p){*p={11,22,33,44};}
#include <cassert>
#include <thread>
#include <filesystem>
#include <fstream>
#include <string>
static_assert(std::atomic<uint32_t>::is_always_lock_free);
static_assert(std::atomic<uint64_t>::is_always_lock_free);
extern "C" const char* lift_session_build(){return "T471-unit";}
static int captures;
extern "C" void t8_diag_capture_pm4_one_frame(){++captures;}
int main(){
 assert(t8_diag_get(T8_DIAG_HASH)==T8_HASH_TRACKED);
 t8_diag_reset(); for(unsigned i=0;i<4;++i)assert(t8_diag_get(i)==(i==T8_DIAG_HASH ? T8_HASH_TRACKED : 0));
 unsigned limits[]={2,5,2,3};
 for(unsigned i=0;i<4;++i){for(unsigned value=0;value<limits[i];++value){assert(t8_diag_set(i,value)==0);assert(t8_diag_get(i)==value);}assert(t8_diag_set(i,limits[i])==-1);}
 assert(t8_diag_set(4,0)==-1);assert(t8_diag_get(4)==UINT32_MAX);
 auto shaders=t8_diag_shader_options();assert(shaders.mrt_remap&&shaders.lds_barriers&&shaders.requires_restart);
 std::thread writer([]{for(unsigned i=0;i<100000;++i)assert(t8_diag_set(T8_DIAG_HASH,i%5)==0);});
 for(unsigned i=0;i<100000;++i)assert(t8_diag_get(T8_DIAG_HASH)<5);writer.join();
 t8_diag_reset();for(unsigned i=0;i<4;++i)assert(t8_diag_get(i)==(i==T8_DIAG_HASH ? T8_HASH_TRACKED : 0));
 assert(T8::Diag::GcThreshold(100)==100);t8_diag_set(T8_DIAG_GC,T8_GC_AGGRESSIVE);assert(T8::Diag::GcThreshold(100)==75);t8_diag_set(T8_DIAG_GC,T8_GC_RELAXED);assert(T8::Diag::GcThreshold(100)==110);
 T8::Profile::snapshots.Reset();LiftVcProfile p{};p.frames=2;p.R_cp_ns=4000000;p.S_scan_ns=2000000;p.bytes_hashed=1048576;T8::Profile::snapshots.Publish(p);T8::Profile::gpu_ns=6000000;
 T8DiagBreakdown b{};assert(t8_diag_get_breakdown(&b)==0);assert(b.cp_ms==2&&b.scan_ms==1&&b.gpu_ms==3&&b.bytes_hashed_mb==1);assert(t8_diag_get_breakdown(nullptr)<0);
 T8::Profile::cp_pm4_ns=123; T8::Profile::cp_submit_ns=456; T8::Profile::rt_reuploads=7;
 assert(t8_diag_dump_snapshot()==0);assert(t8_diag_dump_snapshot()==0);assert(captures==2);
 unsigned files=0, updated=0;for(auto& entry:std::filesystem::directory_iterator("/tmp/t471-diag-unit/T471-unit")){std::ifstream in(entry.path());std::string text((std::istreambuf_iterator<char>(in)),{});assert(text.find("gpu_ms=3.000000")!=std::string::npos);if(text.find("gpu_wait_ms=11 spin_wait_ms=22 sleep_wait_ms=33 game_cpu_ms=44")!=std::string::npos){assert(text.find("cp_pm4_ns=123")!=std::string::npos);assert(text.find("cp_submit_ns=456")!=std::string::npos);assert(text.find("rt_reuploads=7")!=std::string::npos);assert(text.find("gpu_wait_ms=11 spin_wait_ms=22 sleep_wait_ms=33 game_cpu_ms=44")!=std::string::npos);++updated;}++files;}assert(files>=2 && updated>=2);
 t8_diag_reset();puts("T471_SWITCHES_DEFAULTS_ATOMIC_SNAPSHOT_PASS");
}
