#include "lift_videocore_bridge.h"
#include <pthread.h>
#include <assert.h>
#include <stdio.h>
#include <time.h>
#include <unistd.h>
#include <string.h>
#include "lift_render_job.h"
static pthread_mutex_t m=PTHREAD_MUTEX_INITIALIZER;
static pthread_cond_t c=PTHREAD_COND_INITIALIZER;
static int entered,release_worker,submitted,presented;
static pthread_t producer;
int lift_vc_init(void *w,uint32_t x,uint32_t y,void *g,size_t s){(void)w;(void)x;(void)y;(void)g;(void)s;return 0;}
int lift_vc_register_buffers(uint32_t s,uint32_t n,const uint64_t *a,const LiftVcBufferAttr *b){(void)s;(void)n;(void)a;(void)b;return 0;}
int lift_vc_submit_gfx(const LiftVcSpan *d,uint32_t nd,const LiftVcSpan *b,uint32_t nb){
 assert(!pthread_equal(producer,pthread_self())); assert(nd==1 && nb==1);
 pthread_mutex_lock(&m); int n=++submitted; entered=1; pthread_cond_signal(&c); while(!release_worker) pthread_cond_wait(&c,&m); pthread_mutex_unlock(&m);
 assert(d[0].guest_addr==100 && d[0].words[0]==(uint32_t)(100+n)); assert(b[0].guest_addr==200 && b[0].words[0]==(uint32_t)(200+n)); return 0;
}
int lift_vc_present(uint32_t index,uint64_t arg){assert(index==(uint32_t)presented && arg==(uint64_t)(77+presented));presented++;return 0;}
void lift_vc_invalidate_memory(uint64_t a,size_t s){(void)a;(void)s;}
void lift_vc_shutdown(void){}
int main(void){
 producer=pthread_self(); assert(!lift_vc_bridge_start(NULL,1920,1080,NULL,0));
 uint32_t dw=101,cw=201; LiftVcSpan d={100,&dw,1},b={200,&cw,1};
 assert(!lift_vc_bridge_submit(&d,1,&b,1,0,77));
 pthread_mutex_lock(&m); while(!entered) pthread_cond_wait(&c,&m); pthread_mutex_unlock(&m);
 dw=102;cw=202; assert(!lift_vc_bridge_submit(&d,1,&b,1,1,78)); dw=999;cw=999;
 assert(lift_vc_bridge_submit(&d,1,&b,1,2,79)==-1);
 pthread_mutex_lock(&m);release_worker=1;pthread_cond_signal(&c);pthread_mutex_unlock(&m);
 lift_vc_bridge_stop(); assert(submitted==2 && presented==2);
 unsigned char guest[4096]={0}; uint64_t da=100,ca=200,args[16]={0}; uint32_t bytes=4,dword=101,cword=201;
 memcpy(guest+128,&da,8); memcpy(guest+256,&bytes,4); memcpy(guest+384,&ca,8); memcpy(guest+512,&bytes,4);
 memcpy(guest+da,&dword,4); memcpy(guest+ca,&cword,4); args[5]=1;args[4]=128;args[3]=256;args[2]=384;args[10]=512;
 submitted=presented=entered=0;release_worker=1;assert(!lift_vc_bridge_start(NULL,1920,1080,guest,sizeof(guest))); lift_vc_bridge_attach(guest,sizeof(guest));
 assert(lift_vc_bridge_capture_submit("sceGnmSubmitCommandBuffers",args,guest,sizeof(guest))==1);
 memset(guest+da,0,4);memset(guest+ca,0,4);lift_render_flip(0,77);lift_vc_bridge_stop();
 assert(submitted==1 && presented==1);puts("VC_FIFO_ASYNC_COPY_PASS");return 0;
}
