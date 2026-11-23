// Link-only roots: all E2 bridge operations and the six real backend definitions.
// No GPU execution is claimed or performed by this bank.
#define main abi_six_roots_main
#include "link_bank.cpp"
#undef main
extern "C" {
#include "lift_videocore_bridge.h"
}
auto (*volatile bridge_start_ref)(void*,uint32_t,uint32_t,void*,size_t)=lift_vc_bridge_start;
auto (*volatile bridge_submit_ref)(const LiftVcSpan*,uint32_t,const LiftVcSpan*,uint32_t,uint32_t,uint64_t)=lift_vc_bridge_submit;
void (*volatile bridge_stop_ref)()=lift_vc_bridge_stop;
auto (*volatile bridge_capture_ref)(const char*,const uint64_t*,const uint8_t*,size_t)=lift_vc_bridge_capture_submit;
void (*volatile bridge_failed_ref)()=lift_vc_bridge_submit_failed;
void (*volatile bridge_attach_ref)(const uint8_t*,uint64_t)=lift_vc_bridge_attach;
int main(){return abi_six_roots_main() || !bridge_start_ref || !bridge_submit_ref || !bridge_stop_ref || !bridge_capture_ref || !bridge_failed_ref || !bridge_attach_ref;}
