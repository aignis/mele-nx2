/* Integration: VideoOut release wakes the real cooperative PM4 queue. */
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "../source/lift_pm4_queue.h"
uint8_t *guest;
static uint64_t now;
static unsigned executed;
uint64_t lift_videoout_test_tsc(void) { return 0x1234; }
uint64_t lift_pm4_test_now_ns(void) { return now; }
void me1_yield(void) { now += 1000000; }
int me1_has_runnable_other(void) { return 1; }
void lift_pm4_execute_packet(uint64_t addr, uint64_t len) { (void)addr; (void)len; executed++; }
uint64_t hle_dispatch(const char *name, const uint64_t *args) { (void)args; return strcmp(name,"malloc") ? 0 : 0x100000; }
int me1_gnm_dispatch(const char *n, const uint64_t *a, uint64_t *r) { (void)n;(void)a;*r=0;return 1; }
void lift_equeue_trigger_flip(int32_t h, uint64_t arg) { (void)h;(void)arg; }
int lift_videoout_dispatch(const char *,const uint64_t *,uint64_t *);
static uint64_t call(const char *n,uint64_t d,uint64_t s,uint64_t x,uint64_t c,uint64_t r8) {
    uint64_t a[38]={0},r=0; a[5]=d;a[4]=s;a[3]=x;a[2]=c;a[10]=r8;
    if (!lift_videoout_dispatch(n,a,&r)) abort();
    return r;
}
static void put32(uint64_t a,uint32_t v) { memcpy(guest+a,&v,4); }
static void put64(uint64_t a,uint64_t v) { memcpy(guest+a,&v,8); }
static uint64_t get64(uint64_t a) { uint64_t v; memcpy(&v,guest+a,8); return v; }
#define CHECK(x) do { if (!(x)) { printf("FAIL %d\n", __LINE__); return 1; } } while(0)
int main(void) {
 guest=calloc(1,64u*1024*1024); CHECK(guest);
 CHECK(call("sceVideoOutOpen",0xff,0,0,0,0)==1);
 put32(0x1000+12,1920);put32(0x1000+16,1080);put32(0x1000+20,1920);
 put64(0x2000,0x10000);put64(0x2008,0x20000);
 CHECK(call("sceVideoOutRegisterBuffers",1,0,0x2000,2,0x1000)==0);
 CHECK(call("sceVideoOutGetBufferLabelAddress",1,0x3000,0,0,0)==16);
 uint64_t label=get64(0x3000);
 CHECK(call("sceVideoOutSubmitFlip",1,0,1,111,0)==0 && get64(label)==1);
 CHECK(call("sceGnmInsertWaitFlipDone",0x4000,7,1,0,0)==0);
 put32(0x401c,0xc0001000);put32(0x4020,0);
 CHECK(lift_pm4_enqueue(0x4000,9)==0 && executed==0);
 CHECK(call("sceVideoOutSubmitFlip",1,1,1,222,0)==0);
 CHECK(get64(label)==0 && get64(label+8)==1 && executed==1);
 printf("VideoOut flip release resumes queued WAIT_REG_MEM: PASS\n");return 0;
}
