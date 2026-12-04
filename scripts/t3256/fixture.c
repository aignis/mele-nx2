/* SPDX-License-Identifier: MIT
 * Local OFF composition fixture: manual mark, existing T2712 timer and exit.
 * SDK draw/launcher and time are bank callbacks; no CP capture producer linked.
 */
#include "lift_autobench.h"
#include "lift_capture_exit.h"
#include <assert.h>
#include <stdio.h>
#include <string.h>
static unsigned finalized,launcher;
void lift_capture_exit_finalize(void){++finalized;FILE*f=fopen("session.log","w");assert(f);fputs("RUN_END\n",f);assert(!fclose(f));}
int main(int argc,char**argv){
 int fail=argc>1&&!strcmp(argv[1],"fail");
 const unsigned long long mark=100000;
 LiftBench b;LiftBenchPlan plan={.enabled=1};lift_bench_begin(&b,&plan,mark);
 /* Manual overlay mark: loading is deliberately outside this bank. */
 b.state=LIFT_BENCH_MEASURING;b.marked=1;b.mark_ms=mark;
 assert(lift_capture_exit_begin(2));
 FILE*tele=lift_capture_io_open(fail?"/dev/full":"t8-telemetry.log","w");
 FILE*overlay=lift_capture_io_open("overlay.log","w");assert(tele&&overlay);
 fprintf(overlay,"OVERLAY MARK tramo=1 ts=%llu\n",mark*1000000);
 for(unsigned elapsed=0;elapsed<=100000;elapsed+=1000){
  unsigned long long now=mark+elapsed;uint64_t buttons=0;
  lift_bench_step(&b,now,0,0,&buttons);assert(!buttons);
  printf("HUD menu=0 OFF %u/100 s %s\n",elapsed/1000,b.state==LIFT_BENCH_DONE?"CERRANDO":"MIDIENDO");
  if(elapsed%5000==0)fprintf(tele,"build=offbank run=t3256 tick=%llu SAMPLER seq=%u frames=%u cpu_main_ms=2000 cpu_cp_ms=3000 clk_cpu_mhz=998 clk_gpu_mhz=1007 clk_emc_mhz=3200 errno=0 snapshot_busy=0 snapshot_error=0 final=0\n",now,elapsed/5000,elapsed/100);
  if(elapsed<100000){assert(b.state==LIFT_BENCH_MEASURING);assert(!lift_capture_exit_poll(now));}
 }
 assert(b.state==LIFT_BENCH_DONE);assert(!lift_capture_exit_closed());
 lift_capture_io_close(tele);assert(!lift_capture_exit_closed());lift_capture_io_close(overlay);assert(lift_capture_exit_closed());
 assert(!!lift_capture_exit_error()==fail);
 /* OFF UI owns wording; shared exit helper owns write/error/ack timing. */
 printf("HUD menu=0 OFF %s\n",lift_capture_exit_error()?"ERROR E/S":"GUARDADO");
 assert(!lift_capture_exit_poll(mark+100000));assert(finalized==1);
 lift_capture_exit_presented_revision(mark+100000,lift_capture_exit_revision());
 assert(!lift_capture_exit_poll(mark+101999));
 if(lift_capture_exit_poll(mark+102000))launcher=1;
 assert(launcher&&finalized==1);puts("BANK_LAUNCHER_RETURN");return 0;
}
