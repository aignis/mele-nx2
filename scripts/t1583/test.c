#include <assert.h>
#include <stdarg.h>
#include <stdlib.h>
#include "driver_profile.h"
static unsigned reads,lines,invalid;static unsigned fail;static char output[32768];static size_t used;
bool ouncevk_profile_read(struct ouncevk_profile*p,bool reset){assert(!reset);reads++;memset(p,0,sizeof *p);p->execs=reads*5;p->exec_bytes=reads*64;p->peak_inflight_submissions=9;for(unsigned i=0;i<4;i++){p->timers[i].count=reads*2;p->timers[i].total_us=reads*3;p->timers[i].max_us=99;p->timers[i].buckets[19]=reads;}return reads!=fail;}
void lift_overlay_log(const char*f,...){va_list a;va_start(a,f);used+=vsnprintf(output+used,sizeof(output)-used,f,a);va_end(a);output[used++]='\n';output[used]=0;lines++;if(strstr(f,"invalid"))invalid++;}
static uint64_t n;
static uint64_t clock_ns(void){return ++n;}
int pf_configure(int on){(void)on;return 0;}
void pf_sample_thread(uint64_t ns,uint64_t owner){(void)ns;(void)owner;}
size_t pf_records(const PfSample **p){*p=0;return 0;}
uint64_t pf_lost(void){return 0;}
static void reset(void){reads=lines=invalid=used=0;fail=0;output[0]=0;}
int main(void){
 PdCapture c={0};pd_close(&c,clock_ns);pd_dump(&c,0,0,0);assert(!reads&&!lines);
 pd_start(&c,clock_ns);pd_start(&c,clock_ns);assert(reads==1);pd_close(&c,clock_ns);pd_close(&c,clock_ns);assert(reads==2);
 pd_dump(&c,2,4,3);assert(!invalid&&strstr(output,"execs_delta=5")&&strstr(output,"exec_bytes_delta=64")&&strstr(output,"max_us_end_cumulative=99")&&strstr(output,"peak_inflight_end_cumulative=9")&&strstr(output,"bucket=19 count_delta=1")&&strstr(output,"independent_total_do_not_sum=1"));
 for(unsigned f=1;f<=2;f++){reset();c=(PdCapture){0};fail=f;pd_start(&c,clock_ns);pd_close(&c,clock_ns);pd_dump(&c,1,2,4);assert(invalid==1&&!strstr(output,"execs_delta"));}
 reset();c=(PdCapture){0};pd_start(&c,clock_ns);pd_close(&c,clock_ns);c.end.value.execs=0;pd_dump(&c,1,2,3);assert(invalid==1&&!strstr(output,"execs_delta"));
 reset();c=(PdCapture){0};pd_start(&c,clock_ns);pd_dump(&c,1,2,4);assert(invalid==1);
 reset();c=(PdCapture){0};PfCapture pc={0};assert(!pc_configure(&pc,1,0,45*PF_SECOND));assert(!pc_bind(&pc,1,100));assert(!pc_mark(&pc,100));n=100;pd_tick(&c,&pc,clock_ns);assert(reads==1&&pc.meta.actual_start_ns>c.start.after_ns);
 n=100+45*PF_SECOND;pd_tick(&c,&pc,clock_ns);assert(reads==2&&pc.finished&&pc.meta.state==PC_COMPLETE&&c.end.before_ns>=pc.meta.end_ns);pd_tick(&c,&pc,clock_ns);assert(reads==2);pd_dump(&c,pc.meta.actual_start_ns,pc.meta.end_ns,pc.meta.state);assert(!invalid);
 reset();c=(PdCapture){0};pc=(PfCapture){0};assert(!pc_configure(&pc,0,0,45*PF_SECOND));pd_tick(&c,&pc,clock_ns);pd_dump(&c,0,0,0);assert(!reads&&!lines);
 reset();c=(PdCapture){0};pc=(PfCapture){0};assert(!pc_configure(&pc,1,0,45*PF_SECOND));assert(!pc_bind(&pc,1,100));assert(!pc_mark(&pc,100));n=100;pd_tick(&c,&pc,clock_ns);pc_finish(&pc,n,PC_STOP);pd_close(&c,clock_ns);assert(reads==2&&pc.meta.state==PC_PARTIAL);
 puts("PASS close-once OFF failed-start failed-end regression incomplete units deltas histograms cumulative-peaks");return 0;
}
