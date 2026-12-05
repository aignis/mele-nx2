#include <assert.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <time.h>
#include "lift_off_bench.h"
#include "lift_capture_exit.h"
static uint64_t native_ns,epoch_ns;
static uint64_t armGetSystemTick(void){return native_ns;}
static uint64_t armTicksToNs(uint64_t t){return t;}
static int clock_fixture(int clock,struct timespec*t){(void)clock;t->tv_sec=epoch_ns/1000000000ull;t->tv_nsec=epoch_ns%1000000000ull;return 0;}
#define clock_gettime clock_fixture
#define __SWITCH__ 1
#include "clock_before.inc"
#include "clock_after.inc"
int lift_diag_enabled(void){return 0;}
int lift_telemetry_errno(void){return 0;}
int lift_session_path(char*out,size_t n,const char*name){(void)name;snprintf(out,n,"/tmp/me1-build/t3554/off.jsonl");return 1;}
static unsigned finalizations;
void lift_capture_exit_finalize(void){finalizations++;}
int main(void){
 char text[160];uint64_t mark_ms=123456;
 native_ns=mark_ms*1000000ull;epoch_ns=native_ns+1796139362000ull*1000000ull;
 lift_off_bench_mark(mark_ms);assert(lift_off_bench_active());
 lift_off_bench_text(text,sizeof text,runtime_before()/1000000ull);assert(strstr(text,"1796139362/100 s"));printf("REPRODUCED %s\n",text);
 lift_off_bench_text(text,sizeof text,runtime_after()/1000000ull);assert(strstr(text,"0/100 s"));printf("FIXED %s\n",text);
 native_ns=(mark_ms+99999)*1000000ull;lift_off_bench_poll(native_ns/1000000ull);assert(!lift_capture_exit_closed());lift_off_bench_text(text,sizeof text,runtime_after()/1000000ull);assert(strstr(text,"99/100 s"));
 native_ns=(mark_ms+100000)*1000000ull;lift_off_bench_poll(native_ns/1000000ull);assert(lift_capture_exit_closed());assert(!lift_capture_exit_error());assert(lift_off_bench_revision());
 assert(!lift_capture_exit_poll(mark_ms+100000));assert(finalizations==1);
 unsigned revision=lift_capture_exit_revision();lift_capture_exit_presented_revision(mark_ms+100000,revision);
 assert(!lift_capture_exit_poll(mark_ms+101999));assert(lift_capture_exit_poll(mark_ms+102000));assert(finalizations==1);
 puts("PASS 99999/100000 ms closure, revision acknowledgement, 2000 ms result dwell, one finalization; CP guards untouched");
}
