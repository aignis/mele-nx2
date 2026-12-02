/* Explicit ABI2 test double for the portable controller under QEMU.
 * The host test separately exercises the real shared MPSC ring. */
#include "lift_trace_capture.h"
#include <assert.h>
#include <stdio.h>
#include <string.h>
static const char *root;
static uint64_t tail,head,attempts;
static int active,sealed=1,once;
const char *lift_session_build(void){return "T2247-QEMU";}
const char *lift_session_run(void){return "portable-ABI2-double";}
int lift_session_path(char *out,size_t cap,const char *name){int n=snprintf(out,cap,"%s/%s",root,name);return n>0&&(size_t)n<cap;}
void lift_session_log_line(const char *s){puts(s);}
int lift_session_failure(const char *a,const char *b,int64_t c,uint64_t d,int32_t e,uint32_t f){(void)a;(void)b;(void)c;(void)d;(void)e;(void)f;return 1;}
void lift_threads_trace_snapshot(void){if(active){tail++;attempts++;}}
void lift_threads_trace_snapshot_final(void){lift_threads_trace_snapshot();}
uint64_t t2217_trace_status(uint64_t *s,uint64_t n){assert(n==11);uint64_t v[]={2,1,64,16384,attempts,0,active,head,tail,0,sealed};memcpy(s,v,sizeof v);return 11;}
int t2217_trace_arm(void){if(once)return 0;once=1;active=1;sealed=0;return 1;}
void t2217_trace_stop(void){active=0;sealed=1;}
int t2217_trace_read(uint64_t i,LiftRtEvent *e){if(i!=head||head==tail)return 0;*e=(LiftRtEvent){head+1,1000000000+head,1,139,0,0,0,0};head++;return 1;}
int main(int argc,char **argv){assert(argc==2);root=argv[1];lift_trace_capture_step(1);assert(!active);lift_trace_capture_action();lift_trace_capture_step(1000000000);assert(active);for(unsigned i=0;i<1000;i++){tail+=32;attempts+=32;lift_trace_capture_step(1000000001+i);}lift_trace_capture_step(61000000000ull);for(unsigned i=0;i<1000;i++)lift_trace_capture_step(61000000001ull+i);assert(!active&&sealed&&head==tail);char line[160];lift_trace_capture_line(line,sizeof line);assert(strstr(line,"guardado"));puts("QEMU portable controller PASS; ABI2 test double, not Horizon or real ring execution");return 0;}
