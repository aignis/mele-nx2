#include "active.h"
#include <assert.h>
static uint64_t t2453_fake;
static int t2453_test;
static long t2453_tid;
static unsigned t2453_reads[5];
static uint64_t t2453_last;
static uint64_t t2453_now(void){struct timespec t;if(t2453_test)return t2453_fake;if(clock_gettime(CLOCK_MONOTONIC,&t))abort();return (uint64_t)t.tv_sec*1000000+t.tv_nsec/1000;}
static void t2453_after(const char *name,const uint64_t *a,uint64_t ret){
 if(strcmp(name,"scePadRead")&&strcmp(name,"scePadReadState"))return;
 int ok=!strcmp(name,"scePadRead")?ret>0&&ret<65:ret==0;
 if(!ok||a[4]==0||a[4]>LIFT_GUEST_SIZE-120)return;
 if(!t2450_clock){
  const char *arm=getenv("ME1_ACTIVE_ARM");
  if(!arm||access(arm,F_OK))return;
  t2453_tid=syscall(SYS_gettid);t2450_arm(t2453_now);
  dprintf(1,"T2453_ARMED tid=%ld duration_us=8000000\n",t2453_tid);return;
 }
 if(t2453_tid!=syscall(SYS_gettid)){dprintf(2,"T2453_FAIL concurrent_pad_reader\n");abort();}
 unsigned phase=t2450_delivered(guest+a[4],120,ok);
 if(!phase){dprintf(2,"T2453_FAIL returned_pad_mismatch\n");abort();}
 ++t2453_reads[phase];uint64_t now=t2453_now();
 if(now-t2453_last>=250000){
  t2453_last=now;FILE *f=fopen("active-pad.jsonl","a");if(!f)abort();
  fprintf(f,"{\"phase\":%u,\"elapsed_us\":%llu,\"reads\":%u,\"lx\":%u,\"buttons\":0,\"returned_buffer_verified\":true}\n",phase,(unsigned long long)(now-t2450_start),t2453_reads[phase],guest[a[4]+4]);fclose(f);
 }
}
static int t2453_selftest(void){
 t2453_test=1;assert(lift_arena_map()==0);
 uint64_t a[12]={0},ret;assert(me1_io_hle("scePadInit",a,guest,LIFT_GUEST_SIZE,&ret)&&ret==0);
 assert(me1_io_hle("scePadOpen",a,guest,LIFT_GUEST_SIZE,&ret));a[5]=ret;a[4]=4096;a[3]=1;
 assert(!t2450_clock);unsetenv("ME1_ACTIVE_ARM");t2453_after("scePadReadState",a,0);assert(!t2450_clock);
 char marker[]="/tmp/t2453-arm-XXXXXX";int fd=mkstemp(marker);assert(fd>=0);close(fd);assert(setenv("ME1_ACTIVE_ARM",marker,1)==0);
 t2453_after("scePadReadState",a,0);assert(t2450_clock);assert(unlink(marker)==0);assert(!t2450_arm(t2453_now));
 unsigned xs[]={0,128,255,128,128};
 for(unsigned i=0;i<5;i++)for(unsigned multi=0;multi<2;multi++){
  const char *name=multi?"scePadRead":"scePadReadState";t2453_fake=i*8000000ull+1000;
  assert(me1_io_hle(name,a,guest,LIFT_GUEST_SIZE,&ret));assert(ret==(multi?1:0));
  assert(guest[4100]==xs[i]);t2453_after(name,a,ret);
  unsigned char saved=guest[4101];guest[4101]=0;assert(!t2450_delivered(guest+4096,120,1));guest[4101]=saved;
 }
 assert(t2453_reads[1]==2&&t2453_reads[2]==2&&t2453_reads[3]==2&&t2453_reads[4]==4);
 puts("PASS_T2453_EXACT_ELF_HLE_DELIVERY_10_READS");return 0;
}
