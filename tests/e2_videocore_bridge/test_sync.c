#include "lift_videocore_bridge.h"
#include "lift_render_job.h"
#include "lift_sync.h"
extern void lift_render_enable_stats(int);
#include <assert.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <pthread.h>
static unsigned submits,presents,shutdowns,done;
static int fail;
static unsigned empty_submits;
static unsigned char *memory;
static pthread_mutex_t mu=PTHREAD_MUTEX_INITIALIZER;
static pthread_cond_t cv=PTHREAD_COND_INITIALIZER;
static int blocking,entered,released;
int lift_vc_init(void *w,uint32_t x,uint32_t y,void *g,size_t n) {(void)w;(void)x;(void)y;(void)n;memory=g;return 0;}
int lift_vc_register_buffers(uint32_t s,uint32_t n,const uint64_t *a,const LiftVcBufferAttr *b){(void)s;(void)n;(void)a;(void)b;return 0;}
int lift_vc_submit_gfx(const LiftVcSpan *d,uint32_t nd,const LiftVcSpan *c,uint32_t nc){
#ifdef LIFT_SYNC_CHECKS
 assert(lift_sync_depth==1 && lift_sync_stack[0]->rank==LIFT_LOCK_BRIDGE);
#endif
 lift_render_enable_stats(0); /* bridge(5) -> render(10), including empty submits */
 if(!nd && !nc){empty_submits++;return 0;}
 assert(nd==1 && nc==1 && d[0].words[0]==0x12345678 && c[0].dwords==0);
 assert(memory[900]==42); submits++; if(fail)return -1;
 pthread_mutex_lock(&mu); if(blocking){entered=1;pthread_cond_broadcast(&cv);while(!released)pthread_cond_wait(&cv,&mu);} pthread_mutex_unlock(&mu);
 done=submits;return 0;
}
int lift_vc_present(uint32_t i,uint64_t a){assert(i==2 && a==9 && done==submits);presents++;return 0;}
void lift_vc_invalidate_memory(uint64_t a,size_t n){(void)a;(void)n;}
void lift_vc_shutdown(void){assert(done==submits-!!fail);shutdowns++;}
static void *submit_thread(void *v){uint32_t w=0x12345678;LiftVcSpan d={128,&w,1},c={0};(void)v;assert(!lift_vc_bridge_submit(&d,1,&c,1,0,0));return NULL;}
static void *stop_thread(void *v){(void)v;lift_vc_bridge_stop();return NULL;}
int main(void){
 unsigned char guest[4096]={0}; uint64_t da=128,args[16]={0}; uint32_t len=4,word=0x12345678;
 memcpy(guest+256,&da,8);memcpy(guest+512,&len,4);memcpy(guest+128,&word,4);guest[900]=42;
 args[5]=1;args[4]=256;args[3]=512;
 assert(!lift_vc_bridge_start(NULL,1,1,guest,sizeof guest));lift_vc_bridge_attach(guest,sizeof guest);
 uint64_t empty[16]={0};assert(lift_vc_bridge_capture_submit("sceGnmSubmitCommandBuffers",empty,guest,sizeof guest)==1 && empty_submits==1);
 assert(lift_vc_bridge_capture_submit("sceGnmSubmitCommandBuffers",args,guest,sizeof guest)==1);
 assert(submits==1 && done==1 && !presents);guest[900]=7;guest[900]=42;
 assert(lift_vc_bridge_capture_submit("sceGnmSubmitCommandBuffers",args,guest,sizeof guest)==1);
 assert(submits==2 && done==2 && !presents);lift_render_flip(-1,9);assert(!presents);lift_render_flip(2,9);assert(presents==1);
 uint32_t zero=0;memcpy(guest+512,&zero,4);
 assert(lift_vc_bridge_capture_submit("sceGnmSubmitCommandBuffers",args,guest,sizeof guest)==-1 && submits==2);
 memcpy(guest+512,&len,4);fail=1;assert(lift_vc_bridge_capture_submit("sceGnmSubmitCommandBuffers",args,guest,sizeof guest)==-1 && submits==3);
 lift_vc_bridge_stop();assert(shutdowns==1);lift_vc_bridge_stop();assert(shutdowns==1);
 assert(lift_vc_bridge_capture_submit("sceGnmSubmitCommandBuffers",args,guest,sizeof guest)==0);
 fail=0;assert(!lift_vc_bridge_start(NULL,1,1,guest,sizeof guest)); blocking=1;
 pthread_t st,stop;assert(!pthread_create(&st,NULL,submit_thread,NULL));
 pthread_mutex_lock(&mu);while(!entered)pthread_cond_wait(&cv,&mu);pthread_mutex_unlock(&mu);
 assert(!pthread_create(&stop,NULL,stop_thread,NULL));
 pthread_mutex_lock(&mu);released=1;pthread_cond_broadcast(&cv);pthread_mutex_unlock(&mu);
 assert(!pthread_join(st,NULL) && !pthread_join(stop,NULL));assert(shutdowns==2 && done==submits);
 puts("VC_SYNC_ORDER_PASS");
}
