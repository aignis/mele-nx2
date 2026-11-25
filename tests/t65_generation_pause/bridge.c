#include "lift_generation_pause.h"
#include "lift_videocore_bridge.h"
#include "lift_sync.h"
#include <assert.h>
#include <pthread.h>
#include <stdatomic.h>
#include <stdio.h>
#include <string.h>
#include <unistd.h>
static atomic_int entered,allow;
static int bad_idle;
extern int lift_vc_active;
int lift_vc_submit_gfx(const LiftVcSpan*d,uint32_t nd,const LiftVcSpan*c,uint32_t nc){
 (void)d;(void)nd;(void)c;(void)nc;
 assert(lift_sync_depth==1&&lift_sync_stack[0]->rank==LIFT_LOCK_BRIDGE);
 if(bad_idle)lift_pause_idle_begin("invalid idle while bridge lock retained");
 entered=1;while(!allow)usleep(100);return 0;
}
static void*writer(void*arg){
 (void)arg;lift_pause_guest_begin(88);
 LiftPauseFrame frame=lift_pause_hle_begin("sceGnmSubmitCommandBuffers/bridge synchronous wait");
 assert(!lift_vc_bridge_submit(0,0,0,0,0,0));
 lift_pause_hle_end(frame);lift_pause_guest_end();return 0;
}
int main(int argc,char**argv){
 (void)argv;bad_idle=argc>1;lift_vc_active=1;pthread_t thread;assert(!pthread_create(&thread,0,writer,0));while(!entered)usleep(100);
 uint64_t g=lift_pause_request();LiftPauseReport report;assert(g);
 assert(lift_pause_wait(g,2000000,&report)==ETIMEDOUT);
 assert(report.first_owner==88&&strstr(report.first_label,"bridge synchronous wait")&&!report.all_acked);
 assert(!lift_pause_copy_begin(g)&&lift_pause_resume(g,0)==EBUSY);
 assert(!lift_pause_cancel(g,&report));allow=1;assert(!pthread_join(thread,0));
 printf("T65_FIRST_UNSAFE owner=%llu label=%s wait_ns=%llu pause_ns=%llu bridge_lock=retained copies=0 PASS\n",(unsigned long long)report.first_owner,report.first_label,(unsigned long long)report.wait_ns,(unsigned long long)report.pause_ns);
}
