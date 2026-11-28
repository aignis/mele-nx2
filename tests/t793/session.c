#include "lift_session.h"
#include "lift_cpu_window.h"
#include <assert.h>
#include <stdio.h>
#include <stdint.h>
uint64_t recomp_indirect_hits=100,recomp_indirect_slow=10;
unsigned long recomp_lookup_calls=12;
unsigned lift_hle_calls=0xfffffffeu;
static uint64_t frames=30;
uint64_t lift_render_flips(void){return frames;}
int lift_threads_sample_cpu(char *out,size_t n,int final){(void)final;return snprintf(out,n,"cpu_main_ms=1000");}
int lift_threads_cpu_window(LiftCpuWindowCpu *out){*out=(LiftCpuWindowCpu){.main_ns=1000000000,.guest_ns=2000000000,.valid=1,.guest_complete=1};return 1;}
int main(int argc,char **argv){assert(argc==3);assert(lift_session_start(argv[1],"1234567890abcdef1234567890abcdef",1,2));assert(lift_session_attach_path(argv[2]));assert(lift_profile_sample(1000,0));recomp_indirect_hits=1000;recomp_indirect_slow=21;recomp_lookup_calls=26;lift_hle_calls=2;frames=130;assert(lift_profile_sample(6000,1));lift_session_end();puts("CPU5_SESSION_PASS");return 0;}
