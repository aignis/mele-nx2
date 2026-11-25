#define _GNU_SOURCE
#include "lift_generation_pause.h"
#include "lift_sync.h"
#include <assert.h>
#include <pthread.h>
#include <stdatomic.h>
#include <stdio.h>
#include <string.h>
#include <unistd.h>
static int fail_alloc=-1,live_alloc;
static void*t79_malloc(size_t n){if(fail_alloc==0)return NULL;if(fail_alloc>0)--fail_alloc;void*p=malloc(n);if(p)live_alloc++;return p;}
static void t79_free(void*p){if(p)live_alloc--;free(p);}
#define malloc t79_malloc
#define free t79_free
#include "lift_videocore_bridge.c"
#undef malloc
#undef free
static atomic_int backend_entered,download_done,first_returned,second_returned;
static unsigned calls,context_live,shutdowns;static uint8_t guest_bytes[4096],final_bytes[64];
static uint32_t direct_words[4]={0x11,0x22,0x33,0x44};
static void wait_flag(atomic_int*p){for(unsigned n=0;!atomic_load(p);n++){assert(n<100000);usleep(100);}}
int lift_vc_init(void*w,uint32_t x,uint32_t y,void*g,size_t z){(void)w;(void)x;(void)y;(void)g;(void)z;assert(!context_live);context_live=1;return 0;}
void lift_vc_shutdown(void){wait_flag(&second_returned);assert(context_live&&calls==2);context_live=0;shutdowns++;}
int lift_vc_present(uint32_t i,uint64_t a){(void)i;(void)a;assert(context_live);return 0;}
void lift_render_set_sink(LiftRenderSink s,void*p){(void)s;(void)p;}
void lift_render_set_guest(const uint8_t*p,uint64_t n){(void)p;(void)n;}
int lift_vc_submit_gfx(const LiftVcSpan*d,uint32_t nd,const LiftVcSpan*c,uint32_t nc){
 assert(context_live&&nd==1&&nc==1&&!c[0].dwords&&!lift_sync_depth);
 assert(lift_mutex_try_lock(&bridge_lock));lift_mutex_unlock(&bridge_lock);
 unsigned index=calls++;const uint32_t *words=d[0].words;
 if(!index){assert(words!=direct_words&&words[0]==0x11);backend_entered=1;wait_flag(&download_done);assert(words[0]==0x11&&words[3]==0x44);}
 else{assert(words[0]==0x55&&words[1]==0x66);wait_flag(&first_returned);}
 return 0;
}
static void *first(void*p){(void)p;lift_pause_guest_begin(1);LiftPauseFrame f=lift_pause_hle_begin("sceGnmSubmitCommandBuffers/direct");
 LiftVcSpan d={0x100,direct_words,4},c={0};assert(lift_vc_bridge_submit(&d,1,&c,1,0,0)==0);
 assert(download_done&&!memcmp(final_bytes,"GPU!",4));first_returned=1;lift_pause_hle_end(f);lift_pause_guest_end();return 0;}
static void *second(void*p){(void)p;lift_pause_guest_begin(2);LiftPauseFrame f=lift_pause_hle_begin("sceGnmSubmitCommandBuffers/capture");uint64_t a[38]={0};a[5]=1;a[4]=0x20;a[3]=0x30;
 assert(lift_vc_bridge_capture_submit("sceGnmSubmitCommandBuffers",a,guest_bytes,sizeof guest_bytes)==1);
 assert(first_returned);second_returned=1;lift_pause_hle_end(f);lift_pause_guest_end();return 0;}
static void *stopper(void*p){(void)p;lift_pause_guest_begin(3);LiftPauseFrame f=lift_pause_hle_begin("shutdown queued after submits");lift_vc_bridge_stop();lift_pause_hle_end(f);lift_pause_guest_end();return 0;}
static void *download(void*p){(void)p;uint64_t g=lift_pause_request();LiftPauseReport out;assert(g&&!lift_pause_wait(g,1000000000,&out)&&out.all_acked&&!out.active);
 assert(lift_pause_copy_begin(g));memset(final_bytes,0x7a,sizeof final_bytes);memcpy(final_bytes,"GPU!",4);lift_pause_copy_end(g);assert(!lift_pause_resume(g,&out));
 printf("DOWNLOAD generation=%llu wait_ns=%llu pause_ns=%llu bytes=64 ack=all PASS\n",(unsigned long long)g,(unsigned long long)out.wait_ns,(unsigned long long)out.pause_ns);download_done=1;return 0;}
int main(void){assert(!lift_vc_bridge_start(0,1,1,guest_bytes,sizeof guest_bytes));assert(lift_vc_bridge_submit(NULL,1,NULL,1,0,0)==-1);
 LiftVcSpan fd={0x100,direct_words,4},fc={0x200,direct_words,1};fail_alloc=1;
 assert(lift_vc_bridge_submit(&fd,1,&fc,1,0,0)==-1&&!live_alloc);fail_alloc=-1;
 uint64_t addr=0x100;uint32_t size=8,words[2]={0x55,0x66};memcpy(guest_bytes+0x20,&addr,8);memcpy(guest_bytes+0x30,&size,4);memcpy(guest_bytes+addr,words,8);
 pthread_t a,b,c,stop;assert(!pthread_create(&a,0,first,0));wait_flag(&backend_entered);assert(!pthread_create(&b,0,second,0));
 for(unsigned n=0;;n++){LOCK();int queued=next_ticket==5;UNLOCK();if(queued)break;assert(n<100000);usleep(100);}
 assert(!pthread_create(&stop,0,stopper,0));
 /* Ticket reservation precedes capture. Wait until both registered writers are
  * idle, proving that all input snapshots are complete, before changing inputs. */
 LiftPauseReport snapshot;for(unsigned n=0;;n++){lift_pause_snapshot(&snapshot);if(snapshot.registered==3&&!snapshot.active)break;assert(n<100000);usleep(100);}
 memset(direct_words,0xee,sizeof direct_words);memset(guest_bytes,0xdd,sizeof guest_bytes);
 assert(!pthread_create(&c,0,download,0));assert(!pthread_join(c,0));assert(!pthread_join(a,0));assert(!pthread_join(b,0));
 assert(!pthread_join(stop,0));assert(first_returned&&second_returned&&calls==2&&!context_live&&shutdowns==1&&!live_alloc);
 FILE*out=fopen("final.bin","wb");assert(out&&fwrite(final_bytes,1,64,out)==64);fclose(out);
 lift_pause_snapshot(&snapshot);assert(!snapshot.registered&&!snapshot.generation);puts("BRIDGE snapshots=immutable context=pinned returns=1,2 shutdown=after-drain locks=0 PASS");
}
