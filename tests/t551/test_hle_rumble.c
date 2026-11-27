/* Reuse the actuator mocks and run their complete behavior suite first. */
#define main t549_main
#include "../t549/test_rumble.c"
#undef main
#include "lift_hle_io.h"
#include <string.h>

static _Thread_local unsigned locks;
int __real_pthread_mutex_lock(pthread_mutex_t*);
int __real_pthread_mutex_unlock(pthread_mutex_t*);
int __wrap_pthread_mutex_lock(pthread_mutex_t* m) {
 int rc=__real_pthread_mutex_lock(m); if(!rc) ++locks; return rc;
}
int __wrap_pthread_mutex_unlock(pthread_mutex_t* m) {
 assert(locks); --locks; return __real_pthread_mutex_unlock(m);
}
void test_assert_no_io_lock(void) { assert(!locks); }
static uint8_t guest[64];
static uint64_t call(const char *name,uint64_t handle,uint64_t ptr) {
 uint64_t args[38]={0},ret=0xdeadbeef;
 args[5]=handle;args[4]=ptr;
 unsigned before=sends;
 assert(me1_io_hle(name,args,guest,sizeof guest,&ret));
 assert(sends==before); /* HLE may publish atomics, never talk to HID. */
 assert(!locks);
 return ret;
}
static void *hle_producer(void *unused) {
 (void)unused; assert(call("scePadSetVibration",1,1)==0); return NULL;
}
int main(void) {
 assert(!t549_main());
 tick();
 me1_io_reset();me1_io_set_strict(1);
 assert(call("scePadSetVibration",1,1)==ME1_PAD_ERROR_NOT_INITIALIZED);
 assert(call("scePadInit",0,0)==0);
 assert(call("scePadSetVibration",1,1)==ME1_PAD_ERROR_INVALID_HANDLE);
 assert(call("scePadOpen",0,0)==1);
 /* Raw guest wire payload, deliberately unequal and at an odd address.
  * No LiftRumbleParams construction: byte +0 is large, byte +1 is small. */
 _Static_assert(offsetof(LiftRumbleParams,large_motor)==0,"guest large offset");
 _Static_assert(offsetof(LiftRumbleParams,small_motor)==1,"guest small offset");
 guest[1]=0x35;guest[2]=0xca;
 pthread_t worker;assert(!pthread_create(&worker,NULL,hle_producer,NULL));
 assert(!pthread_join(worker,NULL));tick();
 assert((lift_rumble_snapshot() & 0xffff)==0x35ca);
 for(int i=0;i<2;i++) {
  assert(fabsf(last[i].amp_low-53.f/255)<1e-6);
  assert(fabsf(last[i].amp_high-202.f/255)<1e-6);
  assert(last[i].freq_low==160.f && last[i].freq_high==320.f);
 }
 puts("T558 ABI PASS: guest[+0]=53 -> low 53/255 at 160 Hz; guest[+1]=202 -> high 202/255 at 320 Hz, both actuators");
 uint64_t published=lift_rumble_snapshot();
 assert(call("scePadSetVibration",2,1)==ME1_PAD_ERROR_INVALID_HANDLE);
 assert(call("scePadSetVibration",0x100000001ULL,1)==ME1_PAD_ERROR_INVALID_HANDLE);
 for(unsigned i=0;i<4;i++) {
  uint64_t ptrs[]={0,63,64,UINT64_MAX};
  assert(call("scePadSetVibration",1,ptrs[i])==ME1_PAD_ERROR_INVALID_ARG);
 }
 uint64_t args[38]={0},ret=0;args[5]=1;args[4]=1;
 assert(me1_io_hle("scePadSetVibration",args,NULL,64,&ret));
 assert(ret==ME1_PAD_ERROR_INVALID_ARG && lift_rumble_snapshot()==published);
 guest[62]=255;guest[63]=0;
 assert(call("scePadSetVibration",1,62)==0);tick();
 for(int i=0;i<2;i++) assert(last[i].amp_low==1 && last[i].amp_high==0); /* large only, exact upper bound */
 guest[62]=0;guest[63]=255;
 assert(call("scePadSetVibration",1,62)==0);tick();
 for(int i=0;i<2;i++) assert(last[i].amp_low==0 && last[i].amp_high==1); /* small only */
 puts("T558 ISOLATION PASS: raw guest {255,0} -> low only; {0,255} -> high only, both actuators");
 guest[1]=guest[2]=0;assert(call("scePadSetVibration",1,1)==0);tick();
 assert(last[0].amp_low==0 && last[0].amp_high==0);
 guest[1]=guest[2]=255;assert(call("scePadSetVibration",1,1)==0);tick();
 unsigned stopped=stops;assert(call("scePadClose",1,0)==0);tick();
 assert(stops>=stopped+2 && last[0].amp_low==0);
 assert(call("scePadSetVibration",1,1)==ME1_PAD_ERROR_INVALID_HANDLE);
 me1_io_set_strict(0);assert(call("scePadSetVibration",1,1)==ME1_PAD_ERROR_INVALID_HANDLE);
 assert(call("scePadOpen",0,0)==1);
 assert(call("scePadSetVibration",1,1)==0);tick();assert(last[0].amp_low==1);
 lift_rumble_tick(0,0,false);assert(last[0].amp_low==0);tick();assert(last[0].amp_low==0);
 assert(call("scePadSetVibration",1,1)==0);tick();assert(last[0].amp_low==1);
 lift_rumble_tick(1,1,true);assert(last[0].amp_low==0);
 assert(call("scePadSetVibration",1,1)==0);lift_rumble_tick(1,1,true);assert(last[0].amp_low==1);
 me1_io_reset();lift_rumble_tick(1,1,true);assert(last[0].amp_low==0);
 assert(call("scePadOpen",0,0)==1);assert(call("scePadSetVibration",1,1)==0);
 lift_rumble_tick(1,1,true);lift_rumble_shutdown();assert(last[0].amp_low==0);
 puts("T551 PASS: guest HLE -> atomic mailbox -> HID; bounds/handle/close/reset/reconnect/exit; no HID under io_lock");
 return 0;
}
