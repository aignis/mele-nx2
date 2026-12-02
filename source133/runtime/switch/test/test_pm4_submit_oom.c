/* Exercise the generated platform GNM submit path with a forced queue allocation failure.
 * Link the generated sw_gnm_driver.o and lift_pm4_queue.c with -DLIFT_PM4_TEST
 * and -Wl,--wrap=calloc,--wrap=free; run the AArch64 binary with qemu-aarch64-static. */
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "../source/lift_pm4_queue.h"
uint8_t *guest;
static int fail_allocation;
static unsigned buffer_count = 1;
static int track_allocations;
static unsigned staged_allocs, staged_frees;
void *__real_calloc(size_t, size_t);
void *__wrap_calloc(size_t n, size_t s) {
 if (fail_allocation && --fail_allocation == 0) return NULL;
 void *p = __real_calloc(n,s); if (p && track_allocations) staged_allocs++; return p;
}
void __real_free(void *);
void __wrap_free(void *p) { if (p && track_allocations) staged_frees++; __real_free(p); }
uint64_t lift_pm4_test_now_ns(void) { return 0; }
void me1_yield(void) { }
int me1_has_runnable_other(void) { return 1; }
int lift_videoout_label_pending(uint64_t addr) { return addr==0x5000 && *(uint32_t *)(guest+addr)!=0; }
int64_t sh(uint64_t op, void *blk) { (void)op; (void)blk; return -1; }
void me1_log(const char *s, uint64_t x) { (void)s; (void)x; }
void me1_puts(const char *s) { (void)s; }
void me1_equeue_signal_flip(int32_t h,uint64_t a) { (void)h; (void)a; }
uint64_t me1_heap_top(void) { return 0x10000000; }
uint64_t me1_direct_top(void) { return 0x40000000; }
int me1_gnm_dispatch(const char *, const uint64_t *, uint64_t *);
extern uint64_t me1_gnm_flips;
static void p32(uint64_t off,uint32_t v) { memcpy(guest+off,&v,4); }
static void p64(uint64_t off,uint64_t v) { memcpy(guest+off,&v,8); }
static uint32_t g32(uint64_t off) { uint32_t v; memcpy(&v,guest+off,4); return v; }
static uint64_t submit(const char *name,int workload) {
 uint64_t a[38]={0},r=0;
 if (workload) { a[4]=buffer_count; a[3]=0x1000; a[2]=0x2000; }
 else { a[5]=buffer_count; a[4]=0x1000; a[3]=0x2000; }
 if (!me1_gnm_dispatch(name,a,&r)) abort();
 return r;
}
#define CHECK(c) do { if (!(c)) { printf("FAIL %d\n",__LINE__); return 1; } } while(0)
int main(void) {
 guest=calloc(1,64u*1024*1024); CHECK(guest);
 p64(0x1000,0x3000); p32(0x2000,20);
 p32(0x3000,0xc0033700); p32(0x3004,0x500); p32(0x3008,0x4000); p32(0x300c,0); p32(0x3010,0x12345678);
 /* Leave one real submission suspended; the failing next submission must not disturb it. */
 p32(0x5000,1); p64(0x1000,0x6000); p32(0x2000,48);
 p32(0x6000,0xc0053c00);p32(0x6004,0x13);p32(0x6008,0x5000);p32(0x600c,0);
 p32(0x6010,0);p32(0x6014,0xffffffff);p32(0x6018,10);
 p32(0x601c,0xc0033700);p32(0x6020,0x500);p32(0x6024,0x4004);p32(0x6028,0);p32(0x602c,0xabcdef01);
 CHECK(submit("sceGnmSubmitCommandBuffers",0)==0 && g32(0x4004)==0);
 p64(0x1000,0x3000);p32(0x2000,20);fail_allocation=1;
 CHECK(submit("sceGnmSubmitCommandBuffers",0)==(uint64_t)-1 && g32(0x4004)==0);
 p32(0x5000,0);lift_pm4_resume();CHECK(g32(0x4004)==0xabcdef01);
 /* Reject the entire three-DCB submit without altering an existing suspended queue. */
 p32(0x5000,1); p32(0x4004,0); p64(0x1000,0x6000); p32(0x2000,48);
 CHECK(submit("sceGnmSubmitCommandBuffers",0)==0 && g32(0x4004)==0);
 buffer_count=3;
 for (unsigned i=0;i<3;i++) {
  uint64_t command=0x7000+0x100*i, target=0x8000+4*i;
  p64(0x1000+8*i,command);p32(0x2000+4*i,20);
  p32(command,0xc0033700);p32(command+4,0x500);p32(command+8,(uint32_t)target);
  p32(command+12,0);p32(command+16,0x11110000+i);p32(target,0);
 }
 p32(0x5000,0); /* Prior WAIT is ready; failure must not advance it. */
 track_allocations=1; fail_allocation=3;
 CHECK(submit("sceGnmSubmitCommandBuffers",0)==(uint64_t)-1 && fail_allocation==0);
 CHECK(staged_allocs==2 && staged_frees==2); track_allocations=0;
 CHECK(g32(0x5000)==0 && g32(0x4004)==0);
 CHECK(g32(0x8000)==0 && g32(0x8004)==0 && g32(0x8008)==0);
 lift_pm4_resume(); CHECK(g32(0x4004)==0xabcdef01);
 CHECK(g32(0x8000)==0 && g32(0x8004)==0 && g32(0x8008)==0);
 CHECK(submit("sceGnmSubmitCommandBuffers",0)==0);
 CHECK(g32(0x8000)==0x11110000 && g32(0x8004)==0x11110001 && g32(0x8008)==0x11110002);
 buffer_count=1;p64(0x1000,0x3000);p32(0x2000,20);
 const char *names[]={"sceGnmSubmitCommandBuffers","sceGnmSubmitCommandBuffersForWorkload","sceGnmSubmitAndFlipCommandBuffers","sceGnmSubmitAndFlipCommandBuffersForWorkload"};
 for (unsigned i=0;i<4;i++) {
  p32(0x4000,0); uint64_t flips=me1_gnm_flips; fail_allocation=1;
  CHECK(submit(names[i],i&1)==(uint64_t)-1); CHECK(!fail_allocation && g32(0x4000)==0 && me1_gnm_flips==flips);
  CHECK(submit(names[i],i&1)==0 && g32(0x4000)==0x12345678);
  CHECK(me1_gnm_flips==flips+(i>=2));
 }
 puts("GNM submit: forced calloc failure reaches guest, later submit succeeds: PASS"); return 0;
}
