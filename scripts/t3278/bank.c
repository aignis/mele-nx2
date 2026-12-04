#include "lift_session.h"
#include "lift_vc_profile.h"
#include "lift_2c0.h"
#include <assert.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>
#include <pthread.h>
int lift_threads_sample_cpu(char *p,size_t n,int f){(void)f;
#ifdef NO_CPU
(void)p;(void)n;return 0;
#else
return snprintf(p,n,"cpu_total=100");
#endif
}
static int stopped;
#ifdef PRESENTATION
static int reads;
static void *contend(void *unused){(void)unused;assert(!lift_profile_sample(6,0));return 0;}
int lift_vc_presentation_snapshot(LiftVcPresentationSnapshot *p){
 pthread_t t;assert(!pthread_create(&t,0,contend,0));pthread_join(t,0);
 assert(p->size==sizeof *p && p->version==1); memset(p,0,sizeof *p);p->size=sizeof *p;p->version=1;
 p->generation=3;p->last_sequence=7;p->completed=5;p->images=3;p->blanks=2;p->failed=2;p->host_sequence=3;p->state=2;p->profile.frames=22;
#ifdef RACING
 p->last_sequence=++reads;
#else
 (void)reads;
#endif
 return 1;
}
#endif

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
 assert(strstr(text,"FATAL_AFFINITY")&&strstr(text,"FATAL_SHUTDOWN")&&strstr(text,"fatal error"));
 assert(strstr(text,"PROFILE valid=1 frames=22"));assert(strstr(text,"message=bad line"));assert(strstr(text,"guest_valid=1")&&strstr(text,"cp_valid=1")&&strstr(text,"pending_ops_valid=1")&&strstr(text,"audio_valid=1"));
 char *stop=strstr(text,"BRIDGE_STOP"),*final=strstr(text,"tick=9 SAMPLER"),*end=strstr(text,"RUN_END");assert(stop&&final&&end&&stop<final&&final<end);assert(strstr(final,"drain_completed=1"));

#ifdef PRESENTATION
 assert(strstr(text,"presentation_images=3 presentation_blanks=2 presentation_failed=2"));
 assert(strstr(text,"presentation_generation=3"));
#if defined(RACING) || defined(NO_CPU)
 assert(strstr(text,"cpu_snapshot_coherent=0"));
#else
 assert(strstr(text,"cpu_snapshot_coherent=1"));
#endif
#else
 assert(strstr(text,"presentation_available=0 presentation_valid=0"));
 assert(strstr(text,"cpu_snapshot_coherent=0"));
#endif
 unlink(a);unlink(b);free(text);puts("PROFILE_INTEGRATION_PASS");
}
