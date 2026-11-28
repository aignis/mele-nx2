/* SPDX-License-Identifier: MIT */
#define _GNU_SOURCE
#include <stdint.h>
#include <stddef.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <assert.h>
#include <fcntl.h>
#include <unistd.h>
#include <sys/mman.h>
#include <sys/stat.h>
#include "import_map.h"
#include "hle_call.h"
#include "lift_videocore_abi.h"
uint8_t *guest;

int lift_vc_active;
static unsigned invalidations;
static uint64_t invalid_addr;
static size_t invalid_size;
unsigned me1_trace_budget;
const uint8_t toc_blob_start[1]={0},toc_blob_end[1]={0};
const char filelist_start[1]={0},filelist_end[1]={0};
struct slot { uint64_t vaddr; uint32_t type; void (*fn)(void); const char *name; };
const struct slot import_slots[1]={{0}};
const unsigned import_slots_len=0;
struct entry { const char *name; void *fn; };
const struct entry shim_table[1]={{0}};
const unsigned shim_table_len=0;
void lift_vc_invalidate_memory(uint64_t a,size_t n){invalidations++;invalid_addr=a;invalid_size=n;}
int lift_vc_bridge_capture_submit(const char *n,const uint64_t *a,const uint8_t *g,size_t z){(void)n;(void)a;(void)g;(void)z;return 0;}
void lift_vc_bridge_submit_failed(void) { abort(); }
const Me1Import *me1_import_by_entry(uint64_t s){(void)s;return NULL;}
const char *me1_name_for(uint64_t s){switch(s){case 0x1000:return "abs";case 0x1010:return "memset";case 0x1020:return "rand";default:return 0;}}
const Me1Import me1_import_map[]={{.guest_entry=0x1000,.resolved_name="abs"},{.guest_entry=0x1010,.resolved_name="memset"}};
const size_t me1_import_map_count=2;
void lift_trace(const char *k,const char *n,uint64_t a,uint64_t b){(void)k;(void)n;(void)a;(void)b;}
void lift_trace_hle(const char *n,uint64_t s,const uint64_t *a,uint64_t r){(void)n;(void)s;(void)a;(void)r;}
void me1_memcpy_note(uint64_t n){(void)n;} void me1_heapwatch_memcpy(uint64_t a,uint64_t b,uint64_t c){(void)a;(void)b;(void)c;}
int me1_io_hle(void){return 0;}
void me1_log(const char *s,uint64_t v){(void)s;(void)v;} void me1_puts(const char *s){(void)s;}
void lift_hle_enter(void){} void lift_hle_leave(void){}
int lift_videoout_dispatch(const char*n,const uint64_t*a,uint64_t*r){return 0;}
int lift_equeue_dispatch(const char*n,const uint64_t*a,uint64_t*r){return 0;}
static _Thread_local int slot=-1;
int me1_current_slot(void){return slot;} void me1_yield(void){} void me1_time_yield(uint64_t n){(void)n;}
int me1_sema_delete(int n){(void)n;return 0;} void me1_thread_exit(uint64_t n){(void)n;abort();}
#define STUB(n) uint64_t n(void){fprintf(stderr,"unexpected %s\n",#n);abort();}
STUB(call_guest_cb) STUB(me1_gnm_dispatch) STUB(me1_key_create) STUB(me1_key_get) STUB(me1_key_set)
STUB(me1_sema_create) STUB(me1_sema_signal) STUB(me1_sema_wait) STUB(me1_thread_create)
STUB(me1_thread_detach) STUB(me1_thread_join) STUB(me1_threads_current_guest_fn) STUB(recomp_lookup_guest)
int64_t host_sh_call(uint64_t op,uint64_t *b){
 switch(op){
 case 0x01:return open((const char *)(uintptr_t)b[0],O_RDONLY);
 case 0x02:return close((int)b[0]);
 case 0x06:{ssize_t n=read((int)b[0],(void *)(uintptr_t)b[1],(size_t)b[2]);return n<0?-1:(int64_t)(b[2]-(uint64_t)n);}
 case 0x0a:return lseek((int)b[0],(off_t)b[1],SEEK_SET)<0?-1:0;
 case 0x0c:{struct stat st;return fstat((int)b[0],&st)?-1:st.st_size;}
 default:return -1;
 }
}
void host_shim_hit(const void *,uint64_t,LiftHleCall *);
static uint64_t call(uint64_t site,uint64_t rdi,uint64_t rsi,uint64_t rdx,uint64_t rcx,uint64_t r8){
 LiftHleCall call={0};call.args[5]=rdi;call.args[4]=rsi;call.args[3]=rdx;call.args[2]=rcx;call.args[10]=r8;
 host_shim_hit((void *)(uintptr_t)0x1000,site,&call);return call.result.value;
}

#include "lift_hle_counts.h"
#include <pthread.h>
#include <sys/syscall.h>
static LiftHleCounts counts;
extern uint64_t test_enter_trampoline(uint8_t*,uint64_t,uint64_t,uint64_t,uint64_t);
extern uintptr_t lift_fast_tbl[];
extern uint64_t lift_fast_plt_base,lift_fast_tbl_count;
extern unsigned lift_fast_hle_enabled;
extern uint64_t lift_fast_memset(uint8_t*,uint64_t,uint64_t,uint64_t);
extern unsigned lift_fast_trace_left;

static uint64_t fallback(uint8_t*g,uint64_t a,uint64_t b,uint64_t c){return UINT64_MAX;}
static void *worker(void *unused) {
 assert(lift_hle_counts_begin()==-1);
 assert(call(0x1000,-9,0,0,0,0)==9);return 0;
}
int main(int argc,char **argv){
 guest=mmap(NULL,0xe0000000ULL,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_ANONYMOUS|MAP_NORESERVE,-1,0);assert(guest!=MAP_FAILED);
 int on=argc>1;
 if(on)assert(!lift_hle_counts_begin());
 uint64_t a=call(0x1000,-7,0,0,0,0),b=call(0x1000,-8,0,0,0,0);
 uint64_t c=call(0x1010,0x2000,65,3,0,0);
 assert(a==7&&b==8&&c==0x2000&&!memcmp(guest+0x2000,"AAA",3));
 lift_fast_trace_left=0;lift_fast_plt_base=0x1000;lift_fast_tbl_count=2;lift_fast_tbl[1]=(uintptr_t)lift_fast_memset;lift_fast_hle_enabled=1;
 assert(test_enter_trampoline(guest,0x1010,0x2010,66,4)==0x2010);
 assert(!memcmp(guest+0x2010,"BBBB",4));
 lift_fast_tbl[0]=(uintptr_t)fallback|1;
 assert(test_enter_trampoline(guest,0x1000,-11,0,0)==11);
 /* Nested observer scopes and slot switches must restore outer attribution. */
 LiftHleCountScope outer,inner;
 lift_hle_counts_enter(123,0xabc,"outer",LHC_GENERAL,&outer);
 lift_hle_counts_phase(LHC_SELECT);lift_hle_counts_compare(0,1);
 lift_hle_counts_enter(124,0xabd,"inner",LHC_GENERAL,&inner);
 lift_hle_counts_compare(0,0);lift_hle_counts_leave(&inner);
 lift_hle_counts_compare(0,1);lift_hle_counts_leave(&outer);
 slot=15;assert(call(0x1000,-10,0,0,0,0)==10);slot=-1;
 pthread_t t;assert(!pthread_create(&t,0,worker,0));assert(!pthread_join(t,0));
 if(on){assert(!lift_hle_counts_end());assert(!lift_hle_counts_read(&counts));
  assert(counts.tid==(uint64_t)syscall(SYS_gettid));printf("IDENTITY tid=%llu pid=%ld slot=%d PASS\n",(unsigned long long)counts.tid,(long)getpid(),me1_current_slot());assert(counts.used==6&&counts.dropped==0);
  unsigned found=0,abs_calls=0,abs_hits=0,abs_misses=0;
  for(unsigned i=0;i<LIFT_HLE_COUNT_ROWS;i++){
   LiftHleCountRow*r=&counts.rows[i];if(!r->calls[0]&&!r->calls[1]&&!r->calls[2])continue;
   printf("COUNT site=%llx name=%s general=%llu fast=%llu fallback=%llu cache=%llu/%llu classify=%llu select=%llu\n",(unsigned long long)r->site,r->name,(unsigned long long)r->calls[0],(unsigned long long)r->calls[1],(unsigned long long)r->calls[2],(unsigned long long)r->cache_hit,(unsigned long long)r->cache_miss,(unsigned long long)r->eq[LHC_CLASSIFY],(unsigned long long)r->eq[LHC_SELECT]);
   if(r->site==0x1000 && r->calls[0]){abs_calls+=r->calls[0];abs_hits+=r->cache_hit;abs_misses+=r->cache_miss;assert(r->eq[1]>0&&r->eq[2]>0);}
   if(r->site==0xabc){assert(r->eq[2]==2);++found;}
  }assert(found==1&&abs_calls==3&&abs_hits==1&&abs_misses==2);
  unsigned fast=0;for(unsigned i=0;i<LIFT_HLE_COUNT_ROWS;i++)fast+=counts.rows[i].calls[LHC_FAST];assert(fast==1);
  unsigned fallbacks=0;for(unsigned i=0;i<LIFT_HLE_COUNT_ROWS;i++)fallbacks+=counts.rows[i].calls[LHC_FAST_FALLBACK];assert(fallbacks==1);
  puts("FAST success=1 fallback=1 PASS");
  assert(!lift_hle_counts_begin());
  for(unsigned i=0;i<10000;i++){LiftHleCountScope f;lift_hle_counts_enter(i+1,i+1,"capacity",LHC_GENERAL,&f);lift_hle_counts_leave(&f);}
  assert(!lift_hle_counts_end());assert(!lift_hle_counts_read(&counts));assert(counts.used<=LIFT_HLE_COUNT_ROWS&&counts.dropped>0);puts("BOUNDED overflow PASS");
 }
 printf("RETURNS %llu %llu %llu bytes=AAA mode=%s PASS\n",(unsigned long long)a,(unsigned long long)b,(unsigned long long)c,on?"ON":"OFF");
}
