#include "lift_cpu_window.h"
#include <assert.h>
#include <string.h>
int main(void){
 LiftCpuWindow s={0};char b[512];LiftCpuWindowCpu cpu={.main_ns=1000000000,.guest_ns=2000000000,.valid=1,.guest_complete=1};
 LiftCpuWindowPoint p={.tick=1000,.frames=30,.hits=100,.slow=10,.lookups=12,.hle=0xfffffffeu,.valid=1};
 assert(lift_cpu_window_format(&s,b,sizeof b,p,cpu));assert(strstr(b,"cpu5_valid=0"));
 p.tick=6000;p.frames=130;p.hits+=900;p.slow+=11;p.lookups+=14;p.hle=2;
 assert(lift_cpu_window_format(&s,b,sizeof b,p,cpu));assert(strstr(b,"cpu5_valid=1"));assert(strstr(b,"cpu5_span_ms=5000"));assert(strstr(b,"cpu5_frames=100"));assert(strstr(b,"cpu5_hits=900"));assert(strstr(b,"cpu5_slow=11"));assert(strstr(b,"cpu5_lookup=14"));assert(strstr(b,"cpu5_hle=4"));assert(strstr(b,"cpu5_guest_us_per_frame=20000.000"));
 cpu.guest_complete=0;p.tick+=5000;p.frames+=100;assert(lift_cpu_window_format(&s,b,sizeof b,p,cpu));assert(strstr(b,"cpu5_main_per_frame_valid=1"));assert(strstr(b,"cpu5_per_frame_valid=0"));cpu.guest_complete=1;
 p.tick+=5000;assert(lift_cpu_window_format(&s,b,sizeof b,p,cpu));assert(strstr(b,"cpu5_per_frame_valid=0"));
 p.frames=1;p.tick+=5000;assert(lift_cpu_window_format(&s,b,sizeof b,p,cpu));assert(strstr(b,"cpu5_valid=0"));
 p.tick-=1;assert(lift_cpu_window_format(&s,b,sizeof b,p,cpu));assert(strstr(b,"cpu5_valid=0"));
 p.tick+=5000;p.valid=0;assert(lift_cpu_window_format(&s,b,sizeof b,p,cpu));assert(strstr(b,"cpu5_valid=0"));
 char big[768];LiftCpuWindow max={0};LiftCpuWindowPoint z={.valid=1};assert(lift_cpu_window_format(&max,big,sizeof big,z,cpu));z.tick=UINT64_MAX;z.frames=1;z.hits=z.slow=z.lookups=UINT64_MAX;z.hle=UINT32_MAX;cpu.main_ns=cpu.guest_ns=UINT64_MAX;assert(lift_cpu_window_format(&max,big,sizeof big,z,cpu));
 assert(!lift_cpu_window_format(&s,b,4,p,cpu));puts("CPU5_WINDOW_PASS");return 0;
}
