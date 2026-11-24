#include "lift_gc_submit.h"
#include "lift_session.h"
#include "lift_vc_profile.h"
#include "lift_2c0.h"
#include "lift_memory_metrics.h"
#include "lift_vma_json.h"
#include <assert.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>
#ifdef LIFT_SESSION_COLLISION_TEST
#include "lift_session.c"
static unsigned fatal_syncs;
int __real_fsync(int);
int __wrap_fsync(int fd){if(fd==fatal_fd)fatal_syncs++;return __real_fsync(fd);}
#endif
int lift_vc_memory_snapshot(LiftVcMemorySample *out){(void)out;return 0;}
static int stopped;
static Lift2c0FatalSink affinity_sink;
static LiftVcShutdownFatalSink shutdown_sink;
void lift_2c0_set_fatal_sink(Lift2c0FatalSink s,void *x){(void)x;affinity_sink=s;}
void lift_vc_shutdown_set_fatal_sink(LiftVcShutdownFatalSink s,void *x){(void)x;shutdown_sink=s;}
void lift_2c0_snapshot(Lift2c0Snapshot *s){memset(s,0,sizeof *s);s->generation=4;for(int i=0;i<4;i++){s->roles[i].valid=1;s->roles[i].chosen=(unsigned)i+1;}}
int lift_vc_profile_snapshot(LiftVcProfile *p){memset(p,0,sizeof *p);p->frames=22;return 1;}
int lift_vc_profile_error_snapshot(LiftVcProfileError *e){memset(e,0,sizeof *e);strcpy(e->message,"bad\nline");e->count=1;return 1;}
void lift_vc_bridge_profile_snapshot(LiftVcBridgeProfile *p){memset(p,0,sizeof *p);p->errors=3;}
int lift_vc_shutdown_snapshot(LiftVcShutdownStatus *s){memset(s,0,sizeof *s);s->drain_attempted=stopped;s->drain_completed=stopped;return stopped;}
int lift_2c0_try_snapshot(Lift2c0Snapshot *s){lift_2c0_snapshot(s);return 1;}
int lift_vc_telemetry_snapshot(LiftVcProfile *p,LiftVcProfileError *e,LiftVcShutdownStatus *s){lift_vc_profile_snapshot(p);lift_vc_profile_error_snapshot(e);lift_vc_shutdown_snapshot(s);return 1;}
extern void lift_profile_integration_register(void);
int main(void){
 char a[]="/tmp/p-main-XXXXXX", b[]="/tmp/p-extra-XXXXXX", fatal_path[]="/tmp/p-fatal-XXXXXX";int z=mkstemp(fatal_path);assert(z>=0);close(z);int x=mkstemp(a),y=mkstemp(b);assert(x>=0&&y>=0);close(x);close(y);
 assert(lift_session_start(a,"0123456789abcdef0123456789abcdef",1,2));assert(lift_session_attach_path(b));assert(lift_session_attach_fatal(fatal_path));lift_profile_integration_register();assert(affinity_sink&&shutdown_sink);assert(lift_profile_sample(5,0));
#ifdef LIFT_SESSION_COLLISION_TEST
 lock(&profile_lock);lock(&sample_lock);
#endif
 Lift2c0Snapshot affinity;lift_2c0_snapshot(&affinity);affinity_sink(&affinity,0);
 LiftVcShutdownStatus fatal={0};fatal.drain_failed=1;fatal.resources_abandoned=1;strcpy(fatal.drain_error,"fatal\nerror");shutdown_sink(&fatal,0);
#ifdef LIFT_SESSION_COLLISION_TEST
 assert(fatal_syncs==3);unlock(&sample_lock);unlock(&profile_lock);
#endif
 FILE *f=fopen(b,"a");assert(f);fputs("BRIDGE_STOP\n",f);fclose(f);stopped=1;assert(lift_profile_sample(9,1));lift_session_end();
 f=fopen(b,"r");assert(f);fseek(f,0,SEEK_END);long n=ftell(f);rewind(f);char *text=calloc(1,n+1);assert(text);assert(fread(text,1,n,f)==(size_t)n);fclose(f);

 assert(strstr(text,"PROFILE valid=1 frames=22"));assert(strstr(text,"message=bad line"));assert(strstr(text,"guest_valid=1")&&strstr(text,"cp_valid=1")&&strstr(text,"pending_ops_valid=1")&&strstr(text,"audio_valid=1"));
 char *stop=strstr(text,"BRIDGE_STOP"),*final=strstr(text,"tick=9 SAMPLER"),*end=strstr(text,"RUN_END");assert(stop&&final&&end&&stop<final&&final<end);assert(strstr(final,"drain_completed=1"));
 f=fopen(fatal_path,"r");assert(f);char fatal_text[4096]={0};assert(fread(fatal_text,1,sizeof fatal_text-1,f)>0);fclose(f);
 assert(strstr(fatal_text,"build=0123456789abcdef0123456789abcdef run=00000000000000010000000000000002"));
 char *tick=strstr(fatal_text,"tick=");assert(tick&&strtoull(tick+5,0,10)>0);tick=strstr(tick+1,"tick=");assert(tick&&strtoull(tick+5,0,10)>0);
 assert(strstr(fatal_text,"FATAL_AFFINITY")&&strstr(fatal_text,"FATAL_SHUTDOWN")&&strstr(fatal_text,"fatal error"));
 unlink(a);unlink(b);unlink(fatal_path);free(text);puts("PROFILE_INTEGRATION_PASS");
}

void lift_vma_json_snapshot(LiftVmaJsonStatus *out){memset(out,0,sizeof(*out));}

int lift_vc_gc_submit_snapshot(LiftGcSubmitSample *out){(void)out;return 0;}
