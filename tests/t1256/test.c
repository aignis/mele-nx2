#include "lift_registered_cpu.h"
#include <switch.h>
#include <assert.h>
#include <stdio.h>
#include <string.h>
#include <time.h>
static uint64_t fake_ns=10000000000ull;
int clock_gettime(clockid_t clk,struct timespec *out){(void)clk;out->tv_sec=fake_ns/1000000000ull;out->tv_nsec=fake_ns%1000000000ull;return 0;}
static unsigned fail_total;
static unsigned calls,ids_calls,fail_core=99,reuse;
static uint64_t tick,identity=42;
Result svcGetThreadId(u64 *id,Handle h){(void)h;ids_calls++;*id=identity+(reuse && (ids_calls%2==0));return 0;}
Result svcGetInfo(u64 *out,unsigned type,Handle h,u64 core){(void)type;(void)h;calls++;if(core==fail_core || (fail_total && core==UINT64_MAX))return 0xf001;*out=core==UINT64_MAX?tick:core==0?tick:0;return 0;}
u64 armGetSystemTickFreq(void){return 1000;}
static uint64_t now(void){struct timespec t;clock_gettime(CLOCK_MONOTONIC,&t);return (uint64_t)t.tv_sec*1000000000ull+t.tv_nsec;}
int main(void){
 LrcState s={0};LrcRead a[3]={{.handle=10,.generation=1},{.handle=20,.generation=2}};
 LrcWindow w=lrc_step(&s,a,2,1000000000,0);assert(!w.valid[6]);
 a[0].ticks[0]=a[0].ticks[6]=400;a[1].ticks[1]=a[1].ticks[6]=200;
 w=lrc_step(&s,a,2,2000000000,60);assert(w.valid[6] && w.ticks[6]==600 && w.ticks[0]+w.ticks[1]==600 && w.frames==60);
 /* Migrate to C5: total remains sum of cumulative per-core deltas. */
 a[0].ticks[5]=300;a[0].ticks[6]+=300;
 w=lrc_step(&s,a,2,3000000000,90);assert(w.valid[5] && w.ticks[5]==300 && w.ticks[6]==300);
 a[2]=a[0];w=lrc_step(&s,a,3,4000000000,120);assert(w.threads==2 && w.valid[6]);
 /* Same handle, new generation never inherits its previous ticks. */
 a[0].generation=3;w=lrc_step(&s,a,2,5000000000,150);assert(!w.valid[6]);
 w=lrc_step(&s,a,1,6000000000,180);assert(!w.valid[6]);
 w=lrc_step(&s,a,1,7000000000,180);assert(w.valid[6] && w.frames==0);
 a[0].rc[4]=0xbeef;w=lrc_step(&s,a,1,8000000000,210);assert(w.valid[6] && !w.valid[4] && w.rc[4]==0xbeef);
 a[0].rc[4]=0;w=lrc_step(&s,a,1,9000000000,240);assert(!w.valid[4]);
 w=lrc_step(&s,a,1,10000000000ull,270);assert(w.valid[4]);
 a[0].ticks[6]=0;w=lrc_step(&s,a,1,11000000000ull,300);assert(!w.valid[6]);
 uint32_t handles[]={9,9};uint64_t ids[]={42,42};char buf[1024];uint64_t ns=now();
 lift_registered_cpu_sample(handles,ids,2,ns);assert(calls==0);
 lift_registered_cpu_set(1);lift_registered_cpu_sample(handles,ids,2,ns);assert(calls==7);lift_registered_cpu_format(buf,sizeof buf);assert(strstr(buf,"N/D"));
 lift_registered_cpu_sample(handles,ids,2,ns+999999999);assert(calls==7);
 /* Real clock for HUD freshness, advance mocked sampling timestamps by reset. */
 fake_ns=ns+1000000000;tick=100;lift_registered_cpu_frame();lift_registered_cpu_sample(handles,ids,2,ns+1000000000);assert(calls==14 && ids_calls==4);lift_registered_cpu_format(buf,sizeof buf);assert(strstr(buf,"100.00 ms/frame") && strstr(buf,"C0 10.0%") && !strstr(buf,"N/D"));
 fake_ns=ns+2000000000;fail_core=5;lift_registered_cpu_frame();lift_registered_cpu_sample(handles,ids,2,ns+2000000000);assert(calls==21);lift_registered_cpu_format(buf,sizeof buf);assert(strstr(buf,"C5 N/D rc=0000f001") && strstr(buf,"CPU 0.00 ms/frame"));
 fake_ns=ns+2500000000;fail_core=4;lift_registered_cpu_sample(handles,ids,2,fake_ns);assert(calls==21);
 fake_ns=ns+3000000000;fail_total=1;lift_registered_cpu_frame();lift_registered_cpu_sample(handles,ids,2,fake_ns);lift_registered_cpu_format(buf,sizeof buf);assert(strstr(buf,"CPU N/D tiempo/frame N/D") && strstr(buf,"C4 N/D rc=0000f001"));unsigned before_off=calls;
 lift_registered_cpu_set(0);lift_registered_cpu_format(buf,sizeof buf);assert(strstr(buf,"N/D"));
 lift_registered_cpu_sample(handles,ids,2,ns+4000000000);assert(calls==before_off);
 lift_registered_cpu_set(1);reuse=1;lift_registered_cpu_sample(handles,ids,2,now());lift_registered_cpu_format(buf,sizeof buf);assert(strstr(buf,"N/D"));
 puts("PASS sums migration dedup generations close reuse errors C4/C5 rollback no-frames cadence OFF reset");
}
