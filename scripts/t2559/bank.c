/* Controlled bridge admission/CP ownership bank, not a physical renderer test. */
#include "lift_videocore_bridge.h"
#include "lift_render_job.h"
#include "t2552_consume_hooks.h"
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
 if(lift_r0_enabled()) {
  const void *source=(void*)0x1234,*task=(void*)(uintptr_t)(0x10000+admitted);uint64_t ticket=admitted+1;
  LiftVcSpan *dd=&held[admitted][0],*cc=&held[admitted][1];
  lift_r0_event(R0_ADMIT,NULL,0,dd->words,dd->words,dd->dwords,dd->guest_addr,0);
  lift_r0_event(R0_ADMIT,NULL,0,cc->words,cc->words,cc->dwords,cc->guest_addr,1);
  lift_r0_event(R0_BIND,source,ticket,task,NULL,0,0,0);
  lift_r0_event(R0_BIND,source,ticket,task,dd->words,dd->dwords,0,0);
  lift_r0_event(R0_BIND,source,ticket,task,cc->words,cc->dwords,0,1);
 }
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

#include <pthread.h>

static void consume(unsigned i){const void *src=(void*)0x1234,*task=(void*)(uintptr_t)(0x10000+i);
 lift_r0_event(R0_ENTER,src,0,task,NULL,0,0,0);
 for(unsigned route=0;route<2;++route){LiftVcSpan *p=&held[i][route];if(p->dwords)lift_r0_event(R0_READ_VERSION,src,0,NULL,p->words,p->dwords,0,route);}
 lift_r0_event(R0_LEAVE,src,0,task,NULL,0,0,0);lift_r0_event(R0_CP_DONE,src,i+1,NULL,NULL,0,0,0);
}
static void *consumer(void *unused){(void)unused;consume(0);consume(1);return NULL;}
int main(int argc,char **argv){assert(argc==2);unsigned char f4[32]={1},back[32]={2};
 assert(!lift_r0_enabled());assert(!lift_vc_bridge_frame_begin(argv[1],f4,back));assert(lift_r0_enabled());assert(!lift_vc_bridge_start(NULL,1920,1080,g,sizeof g));
 args[5]=1;args[4]=0x100;args[3]=0x200;args[2]=0x300;args[10]=0x400;
 put64(0x100,0x500);put32(0x200,8);put64(0x300,0x600);put32(0x400,8);
 put32(0x500,0xc0001000);put32(0x504,0xaaaa);put32(0x600,0xc0001000);put32(0x604,0x1111);assert(submit()==1);
 put32(0x504,0xbbbb);put32(0x604,0x2222);assert(submit()==1);
 pthread_t t;assert(!pthread_create(&t,NULL,consumer,NULL));pthread_join(t,NULL);
 assert(!lift_vc_bridge_frame_end());assert(!lift_r0_enabled());release_all();lift_vc_bridge_stop();
 lift_r0_event(R0_READ_VERSION,NULL,0,NULL,NULL,99,0,0); /* OFF has no registry access */
 char bad[4096];snprintf(bad,sizeof bad,"%s-unbound",argv[1]);
 assert(!lift_vc_bridge_frame_begin(bad,f4,back));
 lift_r0_event(R0_READ_VERSION,(void*)0x1234,0,NULL,(const uint32_t*)g,2,0,0);
 assert(lift_vc_bridge_frame_end()==-1);assert(!lift_r0_enabled());
 puts("HOOK_ADAPTER_OK A_B root_task_ticket READ_VERSION CP_DONE close OFF controlled_decoder_GPU");
}
