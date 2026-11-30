#include <assert.h>
#include <stdarg.h>
#include <string.h>
#include <stdio.h>
#include "../../runtime/switch/source/lift_perf.c"
static uint64_t now=1,read_at;static unsigned selection,calls,requests[100],reject,clkfail,pcvfail,query_count;
static int status_applied;static unsigned status_rc;static char logs[32768];
uint64_t armGetSystemTick(void){return now;}uint64_t armTicksToNs(uint64_t x){return x;}
uint64_t lift_instrumentation_state(void){return 1;} // transition clocks must work even in light mode
unsigned lift_overlay_is_open(void){return 0;}
unsigned lift_overlay_apm_mode(void){return selection;}uint64_t lift_overlay_disk_read_time(void){return read_at;}
void lift_overlay_log(const char*fmt,...){va_list ap;va_start(ap,fmt);size_t n=strlen(logs);vsnprintf(logs+n,sizeof logs-n,fmt,ap);va_end(ap);}
void lift_overlay_set_apm_result(int a,unsigned r){status_applied=a;status_rc=r;}
Result appletInitialize(void){return 0;}unsigned appletGetOperationMode(void){return AppletOperationMode_Console;}
Result appletSetCpuBoostMode(ApmCpuBoostMode mode){assert(calls<100);requests[calls++]=mode;return reject?0x1234:0;}
Result clkrstInitialize(void){return clkfail?0x55:0;}void clkrstExit(void){}
Result clkrstOpenSession(ClkrstSession*s,PcvModuleId id,unsigned v){assert(v==3);s->id=id;return 0;}
Result clkrstGetClockRate(ClkrstSession*s,u32*hz){++query_count;*hz=s->id==0?998000000:1007000000;return 0;}
void clkrstCloseSession(ClkrstSession*s){(void)s;}
Result pcvInitialize(void){return pcvfail?0x66:0;}void pcvExit(void){}
Result pcvGetClockRate(PcvModule m,u32*hz){(void)m;++query_count;*hz=777000000;return 0;}
static void tick(uint64_t ns){now=ns;lift_perf_overlay_tick();}
int main(void){
 selection=2;lift_perf_boost_start();assert(calls==1&&requests[0]==0); // saved Carga never controls boot
 selection=0;tick(100);assert(calls==1);
 selection=1;tick(200);assert(requests[calls-1]==2&&status_applied==1);
 selection=2;tick(300);assert(requests[calls-1]==1&&status_applied==2);
 selection=0;tick(400);assert(requests[calls-1]==0&&status_applied==0); // manual FastLoad exit
 selection=3;read_at=1000000000;tick(read_at);assert(requests[calls-1]==1);unsigned n=calls;
 for(unsigned i=1;i<10;i++){read_at=1000000000ull+i*200000000ull;tick(read_at);}assert(calls==n); // continuous real reads
 tick(read_at+1100000000ull);assert(calls==n); // hysteresis band
 tick(read_at+2999999999ull);assert(calls==n);
 tick(read_at+3000000000ull);assert(calls==n+1&&requests[calls-1]==0&&status_applied==0);
 read_at=now+100;tick(read_at);assert(requests[calls-1]==1);n=calls;
 tick(read_at+1500000000ull);read_at=now;tick(read_at);assert(calls==n); // intermittent reads retain FastLoad
 selection=1;tick(now+1);assert(requests[calls-1]==2&&status_applied==1); // immediate exit Auto
 selection=0;reject=1;tick(now+1);assert(status_applied==1&&status_rc==0x1234);n=calls;
 tick(now+999999999ull);assert(calls==n);tick(now+1);assert(calls==n+1);tick(now+1000000000ull);assert(calls==n+2);tick(now+10000000000ull);assert(calls==n+2); // three attempts, retain last applied
 reject=0;selection=2;tick(now+1);selection=0;clkfail=1;tick(now+1);assert(status_applied==0);char feedback_copy[1024];lift_perf_status_format(feedback_copy,sizeof feedback_copy);assert(strstr(feedback_copy,"CPU 777 GPU 777"));
 selection=2;pcvfail=1;tick(now+1);lift_perf_status_format(feedback_copy,sizeof feedback_copy);assert(strstr(feedback_copy,"CPU=00000066 GPU=00000066"));
 assert(strstr(logs,"stage=before")&&strstr(logs,"stage=after")&&strstr(logs,"stage=settled")&&strstr(logs,"rc=0x1234"));assert(query_count>0);
 clkfail=pcvfail=0;selection=3;read_at=now+1;tick(read_at);reject=1;tick(read_at+3000000000ull);assert(status_applied==2&&status_rc==0x1234);reject=0;read_at=now+1;n=calls;tick(read_at);assert(calls==n+1&&requests[calls-1]==1&&status_rc==0); // new policy target is confirmed even after a rejected exit

 puts("PASS boot Normal, Type2/FastLoad, continuous/pause/intermittent reads, manual exit, reject/retry bound, clkrst/pcv fallback and errors, light-mode clocks");
}
