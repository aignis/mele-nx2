/* SPDX-License-Identifier: MIT */
/* Single-run Switch adapter: no renderer, game thread or synchronization changes. */
#include "lift_autobench.h"
#include "lift_overlay.h"
#include "lift_session.h"
#include <stdio.h>
#include <string.h>
#include <unistd.h>
#include <fcntl.h>
#include <switch.h>
/* Must be supplied by composition with a demonstrated load-complete witness.
 * Weak absence is intentional: it produces LOAD_TIMEOUT, never a false mark. */
extern int lift_autobench_load_ready(void) __attribute__((weak));
extern int lift_diag_enabled(void);
static LiftBench bench;
static FILE *receipt;
static unsigned finished;
static void record(const char *event,uint64_t now) {
 if(!receipt)return;
 if(fprintf(receipt,"{\"event\":\"%s\",\"now_ms\":%llu,\"state\":%u,\"mark_ms\":%llu}\n",event,(unsigned long long)now,bench.state,(unsigned long long)bench.mark_ms)<0 || fflush(receipt) || fsync(fileno(receipt)))bench.state=LIFT_BENCH_ABORT;
}
int lift_autobench_active(void){return bench.state!=LIFT_BENCH_OFF;}
void lift_autobench_init(uint64_t now_ns) {
 LiftBenchPlan plan={0};char cfg[8192];FILE *f=fopen("sdmc:/me1/autobench.cfg","rb");
 if(!f)return;size_t n=fread(cfg,1,sizeof(cfg)-1,f);int bad=ferror(f) || !feof(f);fclose(f);cfg[n]=0;
 int valid=!bad && lift_bench_parse(&plan,cfg);
 if(valid && !plan.enabled)return;
 char path[512];if(!lift_session_path(path,sizeof path,"autobench.jsonl")){bench.state=LIFT_BENCH_ABORT;return;}
 int fd=open(path,O_WRONLY|O_CREAT|O_EXCL,0666);
 if(fd<0){bench.state=LIFT_BENCH_ABORT;return;}receipt=fdopen(fd,"w");if(!receipt){close(fd);bench.state=LIFT_BENCH_ABORT;return;}
 lift_bench_begin(&bench,&plan,now_ns/1000000);
 if(!valid || lift_diag_enabled() || lift_overlay_is_open())bench.state=LIFT_BENCH_ABORT;
 fprintf(receipt,"{\"build\":\"%s\",\"run\":\"%s\",\"config_valid\":%d,\"ready_hook\":%d,\"next_load_supported\":%d,\"chain\":\"single\",\"timeout_ms\":%llu,\"settle_ms\":%llu}\n",lift_session_build(),lift_session_run(),valid,!!lift_autobench_load_ready,envHasNextLoad(),(unsigned long long)plan.timeout_ms,(unsigned long long)plan.settle_ms);
 for(unsigned i=0;i<plan.count;i++)fprintf(receipt,"{\"press\":%u,\"at_ms\":%llu,\"duration_ms\":%llu,\"buttons\":%llu}\n",i,(unsigned long long)plan.press[i].at_ms,(unsigned long long)plan.press[i].duration_ms,(unsigned long long)plan.press[i].buttons);
 record(valid?"START":"INVALID_CONFIG",now_ns/1000000);
 lift_overlay_log("AUTOBENCH active=1 ready_hook=%d chain=single timeout_ms=%llu",!!lift_autobench_load_ready,(unsigned long long)plan.timeout_ms);
}
int lift_autobench_poll(uint64_t now_ns,uint64_t *buttons) {
 if(!lift_autobench_active())return 0;
 unsigned old=bench.state;
 int mark=lift_bench_step(&bench,now_ns/1000000,lift_autobench_load_ready?lift_autobench_load_ready():0,*buttons!=0 || lift_diag_enabled(),buttons);
 if(mark) {
  char line[96];lift_overlay_format_mark(line,sizeof line,1,now_ns);lift_overlay_log("%s",line);record("MARK",now_ns/1000000);
 }
 if(bench.state>=LIFT_BENCH_DONE && !finished) {
  finished=1;const char *event=bench.state==LIFT_BENCH_DONE?"DONE":bench.state==LIFT_BENCH_TIMEOUT?"LOAD_TIMEOUT":"ABORT";
  record(event,now_ns/1000000);lift_overlay_log("AUTOBENCH result=%s elapsed_from_mark_ms=%llu",event,(unsigned long long)(bench.marked?(now_ns/1000000-bench.mark_ms):0));
  if(receipt){fclose(receipt);receipt=0;}
 }
 (void)old;return bench.state>=LIFT_BENCH_DONE;
}
