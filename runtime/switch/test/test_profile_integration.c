#include "lift_session.h"
#include "lift_vc_profile.h"
#include "lift_2c0.h"
#include <assert.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>
void lift_vc_gpu_hash_metrics(uint64_t *v){memset(v,0,5*sizeof(*v));}
static int stopped;
void lift_vkpc_format(char *out,size_t cap){snprintf(out,cap,"vkpc_saves=2 vkpc_save_ms=12.500 vkpc_bytes=4096 vkpc_first_skip=empty_directory vkpc_skip=interval vkpc_profile=ready vkpc_errno=0");}
void t497_cp_counters(uint64_t *v,size_t n){assert(n>=6);for(size_t i=0;i<6;i++)v[i]=i+1;}
static Lift2c0FatalSink affinity_sink;
static LiftVcShutdownFatalSink shutdown_sink;
void lift_2c0_set_fatal_sink(Lift2c0FatalSink s,void *x){(void)x;affinity_sink=s;}
void lift_vc_shutdown_set_fatal_sink(LiftVcShutdownFatalSink s,void *x){(void)x;shutdown_sink=s;}
void lift_2c0_snapshot(Lift2c0Snapshot *s){memset(s,0,sizeof *s);s->generation=4;for(int i=0;i<4;i++){s->roles[i].valid=1;s->roles[i].chosen=(unsigned)i+1;}}
int lift_vc_profile_snapshot(LiftVcProfile *p){memset(p,0,sizeof *p);p->frames=22;return 1;}
int lift_vc_profile_error_snapshot(LiftVcProfileError *e){memset(e,0,sizeof *e);strcpy(e->message,"bad\nline");e->count=1;return 1;}
void lift_vc_bridge_profile_snapshot(LiftVcBridgeProfile *p){memset(p,0,sizeof *p);p->errors=3;}
int lift_vc_shutdown_snapshot(LiftVcShutdownStatus *s){memset(s,0,sizeof *s);s->drain_attempted=stopped;s->drain_completed=stopped;return stopped;}
extern void lift_profile_integration_register(void);
int main(void){
 char a[]="/tmp/p-main-XXXXXX", b[]="/tmp/p-extra-XXXXXX";int x=mkstemp(a),y=mkstemp(b);assert(x>=0&&y>=0);close(x);close(y);
 assert(lift_session_start(a,"0123456789abcdef0123456789abcdef",1,2));assert(lift_session_attach_path(b));lift_profile_integration_register();assert(affinity_sink&&shutdown_sink);assert(lift_profile_sample(5,0));
 Lift2c0Snapshot affinity;lift_2c0_snapshot(&affinity);affinity_sink(&affinity,0);
 LiftVcShutdownStatus fatal={0};fatal.drain_failed=1;fatal.resources_abandoned=1;strcpy(fatal.drain_error,"fatal\nerror");shutdown_sink(&fatal,0);
 FILE *f=fopen(b,"a");assert(f);fputs("BRIDGE_STOP\n",f);fclose(f);stopped=1;assert(lift_profile_sample(9,1));lift_session_end();
 f=fopen(b,"r");assert(f);fseek(f,0,SEEK_END);long n=ftell(f);rewind(f);char *text=calloc(1,n+1);assert(text);assert(fread(text,1,n,f)==(size_t)n);fclose(f);
 assert(strstr(text,"cp_pm4_ns=1 cp_t351_flush_ns=2 cp_upload_ns=3 cp_detile_ns=4 cp_stencil_ns=5 cp_submit_ns=6"));
 assert(strstr(text,"vkpc_saves=2 vkpc_save_ms=12.500 vkpc_bytes=4096"));
 assert(strstr(text,"vkpc_first_skip=empty_directory vkpc_skip=interval vkpc_profile=ready vkpc_errno=0"));
 assert(strstr(text,"FATAL_AFFINITY")&&strstr(text,"FATAL_SHUTDOWN")&&strstr(text,"fatal error"));
 assert(strstr(text,"tick=5 SAMPLER seq=1 errno=0 snapshot_busy=0 snapshot_error=0 final=0 PROFILE valid=1 frames=22"));assert(strstr(text,"message=bad line"));assert(strstr(text,"guest_valid=1")&&strstr(text,"cp_valid=1")&&strstr(text,"pending_ops_valid=1")&&strstr(text,"audio_valid=1"));
 char *stop=strstr(text,"BRIDGE_STOP"),*final=strstr(text,"tick=9 SAMPLER"),*end=strstr(text,"RUN_END");assert(stop&&final&&end&&stop<final&&final<end);assert(strstr(final,"drain_completed=1"));
 unlink(a);unlink(b);free(text);puts("PROFILE_INTEGRATION_PASS");
}
