/* Controlled bridge admission/CP ownership bank, not a physical renderer test. */
#include "lift_videocore_bridge.h"
#include "lift_render_job.h"
#include <assert.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
static void *owners[16]; static LiftVcSpan held[16][2]; static unsigned admitted, calls;
static int deny, fail_write, fail_malloc, live;
void *__real_malloc(size_t);
void *__wrap_malloc(size_t n) { if(fail_malloc && --fail_malloc==0)return NULL;void*p=__real_malloc(n);if(p)live++;return p; }
void __real_free(void*);
void __wrap_free(void*p) { if(p)live--;__real_free(p); }
void lift_render_set_sink(LiftRenderSink s,void*p){(void)s;(void)p;}
void lift_render_set_guest(const uint8_t*g,uint64_t n){(void)g;(void)n;}
int lift_vc_init(void*w,uint32_t x,uint32_t y,void*g,size_t n){return 0;}
void lift_vc_shutdown(void){}
int lift_vc_present(uint32_t i,uint64_t a){return 0;}
int lift_vc_submit_gfx(const LiftVcSpan*d,uint32_t nd,const LiftVcSpan*c,uint32_t nc){return 0;}
int lift_vc_submit_gfx_capture(const LiftVcSpan*d,uint32_t nd,const LiftVcSpan*c,uint32_t nc,LiftVcCapture cap,LiftVcRelease rel,void*ctx){
 if(deny)return -1;
 assert(nd==1&&nc==1); held[admitted][0]=d[0];held[admitted][1]=c[0];
 if(cap(ctx,&held[admitted][0],nd,&held[admitted][1],nc,&owners[admitted]))return -1;
 admitted++;return 0; /* CP deliberately blocked; owners remain live. */
}
static int sink(void*p,uint64_t seq,const LiftVcSpan*d,uint32_t nd,const LiftVcSpan*c,uint32_t nc){
 FILE*f=p;calls++;assert(nd==1&&nc==1);
 assert(d[0].words!=held[admitted][0].words&&c[0].words!=held[admitted][1].words);
 if(fail_write)return -1;
 assert(fwrite(&seq,8,1,f)==1);
 for(unsigned i=0;i<2;i++){const LiftVcSpan*s=i?c:d;uint64_t meta[3]={i,s->guest_addr,s->dwords};assert(fwrite(meta,sizeof meta,1,f)==1);assert(fwrite(s->words,4,s->dwords,f)==s->dwords);}
 return 0;
}
static uint8_t g[8192];static uint64_t args[38];
static void put32(unsigned a,uint32_t v){memcpy(g+a,&v,4);}
static void put64(unsigned a,uint64_t v){memcpy(g+a,&v,8);}
static int submit(void){return lift_vc_bridge_capture_submit("sceGnmSubmitCommandBuffers",args,g,sizeof g);}
static void release_all(void){for(unsigned i=0;i<admitted;i++)free(owners[i]);admitted=0;assert(live==0);}
int main(void){
 FILE*f=tmpfile();assert(f);assert(!lift_vc_bridge_start(NULL,1920,1080,g,sizeof g));
 args[5]=1;args[4]=0x100;args[3]=0x200;args[2]=0x300;args[10]=0x400;
 put64(0x100,0x500);put32(0x200,8);put64(0x300,0x600);put32(0x400,8);
 put32(0x500,0xc0001000);put32(0x504,0xaaaa);put32(0x600,0xc0001000);put32(0x604,0x1111);
 assert(submit()==1&&calls==0&&live==1);release_all(); /* OFF */
 lift_vc_bridge_observe(sink,f);
 assert(submit()==1&&live==1);
 put32(0x504,0xbbbb);put32(0x604,0x2222);
 assert(submit()==1&&live==2);
 assert(held[0][0].words[1]==0xaaaa&&held[1][0].words[1]==0xbbbb);
 assert(held[0][1].words[1]==0x1111&&held[1][1].words[1]==0x2222);
 rewind(f);
 for(unsigned j=0;j<2;j++){uint64_t seq,meta[3];uint32_t words[2];assert(fread(&seq,8,1,f)==1&&seq==j+1);
  for(unsigned i=0;i<2;i++){assert(fread(meta,sizeof meta,1,f)==1&&meta[0]==i&&meta[1]==(i?0x600:0x500)&&meta[2]==2);assert(fread(words,4,2,f)==2&&words[0]==0xc0001000&&words[1]==(i?(j?0x2222:0x1111):(j?0xbbbb:0xaaaa)));}}
 assert(!lift_vc_bridge_observation_failed());release_all();
 fail_write=1;assert(submit()==1&&lift_vc_bridge_observation_failed());release_all();fail_write=0;
 lift_vc_bridge_observe(sink,f);fail_malloc=2;assert(submit()==1&&lift_vc_bridge_observation_failed());release_all();
 lift_vc_bridge_observe(sink,f);fail_malloc=1;assert(submit()==-1&&lift_vc_bridge_observation_failed());release_all();
 lift_vc_bridge_observe(sink,f);deny=1;assert(submit()==-1&&lift_vc_bridge_observation_failed());deny=0;
 lift_vc_bridge_observe(sink,f);assert(submit()==1);unsigned before=calls;lift_vc_bridge_observe(NULL,NULL);
 assert(submit()==1&&calls==before);release_all();
 lift_vc_bridge_observe(sink,f);lift_vc_bridge_stop();assert(lift_vc_bridge_observation_failed());fclose(f);
 puts("PASS: OFF, A/B typed owned bytes serialized/read, CP held, failures, cancellation, no leaked snapshots");
}
