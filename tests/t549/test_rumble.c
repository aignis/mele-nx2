#include "switch.h"
#include "lift_rumble.h"
#include <assert.h>
#include <math.h>
#include <pthread.h>
#include <stdatomic.h>
#include <stddef.h>
#include <stdio.h>

static pthread_t hid_thread;
static unsigned device_type = 1, init_count, init_calls, sends, stops, starts;
static unsigned last_id, last_style, per_device[2];
static bool mount[2] = {true,true};
static bool fail_init, fail_info, fail_mount, fail_send, stress;
static HidVibrationValue last[2];
static unsigned idx(HidVibrationDeviceHandle h) { return h.type_value & 1; }
extern void test_assert_no_io_lock(void) __attribute__((weak));
static void on_hid(void) {
 assert(pthread_equal(pthread_self(),hid_thread));
 if(test_assert_no_io_lock) test_assert_no_io_lock();
}
Result hidInitializeVibrationDevices(HidVibrationDeviceHandle* h,s32 n,HidNpadIdType id,HidNpadStyleTag style) {
 on_hid(); ++init_calls; init_count=n; last_id=id;last_style=style;
 if(fail_init) return 1;
 for(int i=0;i<n;i++) h[i].type_value=id*2+i;
 return 0;
}
Result hidGetVibrationDeviceInfo(HidVibrationDeviceHandle h,HidVibrationDeviceInfo* p) {
 on_hid(); if(fail_info) return 1;
 p->type=device_type; p->position=idx(h)+1; return 0;
}
Result hidIsVibrationDeviceMounted(HidVibrationDeviceHandle h,bool* p) {
 on_hid(); if(fail_mount) return 1; *p=mount[idx(h)];return 0;
}
Result hidSendVibrationValue(HidVibrationDeviceHandle h,const HidVibrationValue* p) {
 on_hid(); assert(device_type!=2); assert(p->freq_low==160 && p->freq_high==320);
 assert(p->amp_low>=0 && p->amp_low<=1 && p->amp_high>=0 && p->amp_high<=1);
 if(stress && (p->amp_low || p->amp_high)) {
  int large=lroundf(p->amp_low*255), small=lroundf(p->amp_high*255);
  assert((large==17 && small==239) || (large==222 && small==31));
 }
 ++sends; ++per_device[idx(h)]; last[idx(h)]=*p;
 if(!p->amp_low && !p->amp_high) ++stops;
 return fail_send ? 1 : 0;
}
Result hidSendVibrationGcErmCommand(HidVibrationDeviceHandle h,HidVibrationGcErmCommand c) {
 on_hid(); (void)h; assert(device_type==2); ++sends;
 if(c==HidVibrationGcErmCommand_StopHard) ++stops;
 else {assert(c==HidVibrationGcErmCommand_Start);++starts;}
 return fail_send ? 1 : 0;
}
static void tick(void) { lift_rumble_tick(0,HidNpadStyleTag_NpadFullKey,true); }
static void set(unsigned large,unsigned small) {
 LiftRumbleParams p={.large_motor=(uint8_t)large,.small_motor=(uint8_t)small}; lift_rumble_set(p);
}
static void *producer(void* arg) {
 (void)arg;
 for(int i=0;i<100000;i++) {set(17,239);set(222,31);if(i%31==0) lift_rumble_stop();}
 return NULL;
}
int main(void) {
 hid_thread=pthread_self();
 _Static_assert(sizeof(LiftRumbleParams)==2,"size");
 _Static_assert(offsetof(LiftRumbleParams,small_motor)==1,"small ABI");
 _Static_assert(offsetof(LiftRumbleParams,large_motor)==0,"large ABI");
 tick(); assert(init_count==2 && last_id==0 && last_style==1);
 unsigned before=sends;
 const uint8_t abi[2]={255,128};
 LiftRumbleParams p; __builtin_memcpy(&p,abi,2); lift_rumble_set(p);tick();
 assert(sends==before+2 && last[0].amp_low==1 && fabsf(last[0].amp_high-128.f/255)<1e-6);
 before=sends;tick();assert(sends==before); /* unchanged values deduplicated */
 set(0,0);tick(); assert(last[0].amp_low==0 && last[1].amp_high==0);
 set(255,0);tick();assert(last[1].amp_low==1 && last[1].amp_high==0);
 set(0,255);tick();assert(last[0].amp_low==0 && last[0].amp_high==1);
 unsigned stopped=stops;lift_rumble_stop();set(64,32);tick();
 assert(stops>=stopped+2 && last[0].amp_low>0); /* close->set retains zero barrier */
 lift_rumble_stop();tick();assert(last[0].amp_low==0);
 set(255,255);tick(); stopped=stops;
 lift_rumble_tick(0,0,false);assert(stops>=stopped+2);
 set(255,255);lift_rumble_tick(0,0,false);tick();assert(last[0].amp_low==0);
 set(255,255);tick();stopped=stops;
 lift_rumble_tick(0,2,true);assert(stops>=stopped+2 && last_style==2 && last[0].amp_low==0);
 set(255,0);lift_rumble_tick(0,2,true);
 lift_rumble_tick(1,1,true);assert(last_id==1 && last[0].amp_low==0);
 tick();set(255,255);tick();mount[1]=false;tick();
 assert(last[0].amp_low==0);before=per_device[1];set(1,1);tick();assert(per_device[1]==before);
 mount[1]=true;tick();assert(last[1].amp_low==0);
 fail_send=true;set(64,0);tick();before=sends;tick();assert(sends==before+2);
 fail_send=false;tick();assert(last[0].amp_low>0);
 fail_send=true;lift_rumble_stop();set(128,0);tick();
 assert(last[0].amp_low==0); /* failed stop cannot be bypassed by new nonzero */
 fail_send=false;tick();assert(last[0].amp_low>0);
 fail_info=true;tick();fail_info=false;tick();assert(last[0].amp_low==0);
 fail_mount=true;tick();fail_mount=false;tick();assert(last[0].amp_low==0);
 lift_rumble_shutdown();fail_init=true;before=init_calls;tick();tick();assert(init_calls==before+2);
 fail_init=false;tick();set(255,255);tick();assert(last[0].amp_low==1);
 lift_rumble_shutdown();device_type=2;
 lift_rumble_tick(0,32,true);assert(init_count==1);set(0,1);lift_rumble_tick(0,32,true);assert(starts>0);
 stopped=stops;set(0,0);lift_rumble_tick(0,32,true);assert(stops==stopped+1);
 lift_rumble_shutdown();device_type=0;before=sends;tick();set(255,255);tick();assert(sends==before);
 lift_rumble_shutdown();device_type=1;
 lift_rumble_tick(0,8,true);assert(init_count==1);
 lift_rumble_tick(0,16,true);assert(init_count==1);
 lift_rumble_shutdown();tick();stress=true;
 pthread_t producer_thread;assert(!pthread_create(&producer_thread,NULL,producer,NULL));
 for(int i=0;i<100000;i++) tick();
 assert(!pthread_join(producer_thread,NULL));stress=false;
 lift_rumble_shutdown();assert(last[0].amp_low==0 && last[1].amp_high==0);
 puts("T549 PASS: ABI, mapping, zero/close, active devices, destination, reconnect, HID failures, atomic pair stress");
 return 0;
}
