#include "lift_videocore_bridge.h"
#include "lift_frame_sink.h"
#include <assert.h>
#include <pthread.h>
static Fv2Sink sink=FV2_SINK_INIT;static uint64_t epoch;
static void *worker(void *opaque){uint64_t id=(uintptr_t)opaque;uint32_t words[2]={0xc0001000,(uint32_t)(0x1000+id)};
 LiftVcSpan d={0x1000,words,2},c={0,NULL,0};assert(!fvs_submit(&sink,epoch,id,id,&d,1,&c,1));
 assert(!fvs_bind(&sink,epoch,id,0,id));
 for(unsigned j=0;j<20;++j){words[1]=(uint32_t)(id*100+j);assert(!fvs_read(&sink,epoch,id,0,id,925,j,0x2000,words,8));words[1]=0xdead;}
 assert(!fvs_done(&sink,epoch,id,0,id,0));return NULL;}
int main(int argc,char **argv){assert(argc==2);unsigned char f4[32]={1},back[32]={2};assert(!fvs_epoch(&sink));
 assert(!fvs_read(&sink,0,1,0,1,925,0,0,NULL,0));
 assert(!fvs_open(&sink,argv[1],f4,back));epoch=fvs_epoch(&sink);
 pthread_t a,b;assert(!pthread_create(&a,NULL,worker,(void*)1));assert(!pthread_create(&b,NULL,worker,(void*)2));pthread_join(a,NULL);pthread_join(b,NULL);
 assert(!fvs_close(&sink,1,0));assert(!fvs_done(&sink,epoch,1,0,999,0));
 char path[4096];snprintf(path,sizeof path,"%s-error",argv[1]);assert(!fvs_open(&sink,path,f4,back));uint64_t fresh=fvs_epoch(&sink);assert(fresh!=epoch);
 assert(!fvs_read(&sink,epoch,1,0,1,925,0,0,NULL,0));assert(fvs_done(&sink,fresh,1,0,999,0));assert(fvs_close(&sink,1,0));
 snprintf(path,sizeof path,"%s-pending",argv[1]);assert(!fvs_open(&sink,path,f4,back));fresh=fvs_epoch(&sink);uint32_t words[2]={0xc0001000,0};LiftVcSpan d={0x1000,words,2},c={0};assert(!fvs_submit(&sink,fresh,1,1,&d,1,&c,1));assert(!fvs_bind(&sink,fresh,1,0,1));assert(fvs_close(&sink,1,0));
 puts("SINK_OK concurrent_versions borrowed_copy stale_epoch sticky_error pending_ticket_close OFF");}
