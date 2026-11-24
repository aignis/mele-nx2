#define _POSIX_C_SOURCE 200809L
#include "lift_audio_silent.h"
#include "lift_hle_io.h"
#include "lift_sync.h"
#include <stdlib.h>
#include <signal.h>
#include <sys/wait.h>
#include <unistd.h>
#include <sys/resource.h>
#include <assert.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <time.h>
static uint8_t guest[65536];
static uint64_t clk, waits, closing_handle;
static int close_on_wait, reset_on_wait;
static int paced;
static uint64_t now(void) { return clk; }
static uint64_t call(const char *n,uint64_t d,uint64_t s,uint64_t x,uint64_t c,uint64_t r8,uint64_t r9) {
 uint64_t a[38]={0}; a[5]=d;a[4]=s;a[3]=x;a[2]=c;a[10]=r8;a[11]=r9;
 uint64_t ret=0; assert(me1_io_hle(n,a,guest,sizeof guest,&ret)==1); return ret;
}
static void wait_until(uint64_t deadline) {
 lift_sync_assert_unlocked();
 me1_io_set_strict(1); /* Would self-deadlock if IO lock were retained. */
 waits++;
 if(close_on_wait) { close_on_wait=0; assert(call("sceAudioOutClose",closing_handle,0,0,0,0,0)==0); assert(call("sceAudioOutOpen",0,0,0,256,48000,2)==closing_handle); }
 if(reset_on_wait){reset_on_wait=0;me1_io_reset();assert(call("sceAudioOutInit",0,0,0,0,0,0)==0);assert(call("sceAudioOutOpen",0,0,0,256,48000,2)==closing_handle);}
 clk=deadline;
}
int main(int argc,char **argv) {
 paced=!getenv("ME1_HOST_AUDIO_BACKPRESSURE") || strcmp(getenv("ME1_HOST_AUDIO_BACKPRESSURE"),"0");
 if(argc>1){assert(!strcmp(argv[1],"bootstrap"));me1_io_set_strict(1);me1_host_audio_test_clock(now,wait_until);assert(call("sceAudioOutInit",0,0,0,0,0,0)==0);uint64_t h=call("sceAudioOutOpen",0,0,0,256,48000,2);assert(call("sceAudioOutOutput",h,0x1000,0,0,0,0)==2048);assert(call("sceAudioOutOutput",h,0x1000,0,0,0,0)==2048);assert(waits==(uint64_t)paced);puts("BOOTSTRAP_WITHOUT_RESET_PASS");return 0;}
 me1_io_set_strict(1);me1_io_reset();me1_host_audio_test_clock(now,wait_until);
 assert(call("sceAudioOutInit",0,0,0,0,0,0)==0);
 uint64_t a=call("sceAudioOutOpen",0,0,0,256,48000,2);
 uint64_t b=call("sceAudioOutOpen",0,0,0,256,48000,1);
 assert(a!=b && a>=0x20000000u && b>=0x20000000u);
 assert(call("sceAudioOutOutput",a,0x1000,0,0,0,0)==2048 && waits==0);
 assert(call("sceAudioOutOutput",b,0x5000,0,0,0,0)==512 && waits==0);
 assert(call("sceAudioOutOutput",a,0x1000,0,0,0,0)==2048 && waits==(uint64_t)paced && clk==(paced?5333334u:0u));
 assert(call("sceAudioOutGetLastOutputTime",a,0x80,0,0,0,0)==0);
 uint64_t last;memcpy(&last,guest+0x80,8);assert(last==(paced?5333u:0u));
 assert(call("sceAudioOutOutput",b,0x5000,0,0,0,0)==512 && waits==(uint64_t)paced);
 assert(call("sceAudioOutOutput",a,0,0,0,0,0)==0 && waits==(uint64_t)(2*paced) && clk==(paced?10666668u:0u));
 assert(call("sceAudioOutOutput",a,65535,0,0,0,0)==ME1_AUDIO_ERROR_INVALID_POINTER);
 assert(call("sceAudioOutOutput",a,0x1000,0,0,0,0)==2048);
 if(paced){closing_handle=a;close_on_wait=1;assert(call("sceAudioOutOutput",a,0x1000,0,0,0,0)==ME1_AUDIO_ERROR_NOT_OPENED);}
 assert(call("sceAudioOutOutput",b,0x5000,0,0,0,0)==512);
 assert(call("sceAudioOutClose",b,0,0,0,0,0)==0);
 if(paced){assert(call("sceAudioOutOutput",a,0x1000,0,0,0,0)==2048);closing_handle=a;reset_on_wait=1;assert(call("sceAudioOutOutput",a,0x1000,0,0,0,0)==ME1_AUDIO_ERROR_NOT_OPENED);}
 me1_io_reset(); assert(call("sceAudioOutInit",0,0,0,0,0,0)==0);
 uint64_t mono=call("sceAudioOutOpen",0,0,0,256,48000,0);
 assert(call("sceAudioOutOutput",mono,0x1000,0,0,0,0)==256);
 assert(call("sceAudioOutClose",mono,0,0,0,0,0)==0);
 uint64_t f=call("sceAudioOutOpen",0,0,0,256,48000,7);
 assert(call("sceAudioOutOutput",f,60000,0,0,0,0)==ME1_AUDIO_ERROR_INVALID_POINTER);
 assert(call("sceAudioOutOutput",f,0x1000,0,0,0,0)==2048);
 assert(call("sceAudioOutClose",f,0,0,0,0,0)==0);
 uint64_t hs[16]; for(int i=0;i<16;i++) hs[i]=call("sceAudioOutOpen",0,0,0,256,48000,i==0?2:1);
 assert(call("sceAudioOutOpen",0,0,0,256,48000,1)==ME1_AUDIO_ERROR_PORT_FULL);
 uint64_t pa=0x1000,pb=0x5000;
 memcpy(guest+0x100,&hs[0],8);memcpy(guest+0x108,&pa,8);
 memcpy(guest+0x110,&hs[1],8);memcpy(guest+0x118,&pb,8);
 assert(call("sceAudioOutOutputs",0x100,2,0,0,0,0)==256);
 uint64_t before=waits, old=clk;
 assert(call("sceAudioOutOutputs",0x100,2,0,0,0,0)==256);
 assert(waits==before+(uint64_t)paced && clk-old==(paced?5333334u:0u));
 memcpy(guest+0x110,&hs[0],8);
 assert(call("sceAudioOutOutputs",0x100,2,0,0,0,0)==ME1_AUDIO_ERROR_INVALID_PORT);
 for(int i=0;i<16;i++) assert(call("sceAudioOutClose",hs[i],0,0,0,0,0)==0);
 me1_host_audio_test_clock(NULL,NULL); me1_io_reset(); assert(call("sceAudioOutInit",0,0,0,0,0,0)==0);
 a=call("sceAudioOutOpen",0,0,0,256,48000,1);
 assert(call("sceAudioOutOutput",a,0x1000,0,0,0,0)==512);
 struct timespec t0,t1; clock_gettime(CLOCK_MONOTONIC,&t0);
 assert(call("sceAudioOutOutput",a,0x1000,0,0,0,0)==512); clock_gettime(CLOCK_MONOTONIC,&t1);
 int64_t elapsed=(int64_t)(t1.tv_sec-t0.tv_sec)*1000000000LL+t1.tv_nsec-t0.tv_nsec;
 if(paced)assert(elapsed>=4000000);
 assert(call("sceAudioOutClose",a,0,0,0,0,0)==0);

 /* Common validation/return transcript: no timing-dependent return units. */
 me1_io_reset();assert(call("sceAudioOutOpen",0,0,0,256,48000,2)==ME1_AUDIO_ERROR_NOT_INIT);
 assert(call("sceAudioOutInit",0,0,0,0,0,0)==0);
 assert(call("sceAudioOutOpen",0,0,0,255,48000,2)==ME1_AUDIO_ERROR_INVALID_SIZE);
 assert(call("sceAudioOutOpen",0,0,0,256,44100,2)==ME1_AUDIO_ERROR_INVALID_SAMPLE_FREQ);
 assert(call("sceAudioOutOpen",0,0,0,256,48000,8)==ME1_AUDIO_ERROR_INVALID_FORMAT);
 for(unsigned fmt=0;fmt<8;fmt++){
  uint64_t h=call("sceAudioOutOpen",0,0,0,256,48000,fmt);unsigned channels=fmt==0||fmt==3?1:fmt==1||fmt==4?2:8;
  uint64_t rc=call("sceAudioOutOutput",h,0x1000,0,0,0,0);assert(rc==256*channels);
  assert(call("sceAudioOutOutput",h,65535,0,0,0,0)==ME1_AUDIO_ERROR_INVALID_POINTER);
  assert(call("sceAudioOutOutput",h,0,0,0,0,0)==0);
  printf("COMMON fmt=%u output=%llu drain=0 pointer_error=%u\n",fmt,(unsigned long long)rc,ME1_AUDIO_ERROR_INVALID_POINTER);
  assert(call("sceAudioOutClose",h,0,0,0,0,0)==0);
 }
 /* Direct sink entry must reject a held runtime lock in BOTH modes. */
 struct rlimit no_core={0,0};setrlimit(RLIMIT_CORE,&no_core);pid_t child=fork();assert(child>=0);
 if(!child){LiftMutex held=LIFT_MUTEX_INITIALIZER(LIFT_LOCK_IO);lift_mutex_lock(&held);uint64_t args[38]={0};me1_host_audio_call("sceAudioOutInit",args,guest,sizeof guest,1);_exit(99);}
 int status;assert(waitpid(child,&status,0)==child);assert(WIFSIGNALED(status) && WTERMSIG(status)==SIGABRT);
 puts("HELD_RUNTIME_LOCK_REJECTED_PASS");
 puts("HOST_AUDIO_SILENT_FAKE_CLOCK_PASS");
}
