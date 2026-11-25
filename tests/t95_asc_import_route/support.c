#include "hle_call.h"
#include "hle_call.h"
#include "lift_sync.h"
#include "import_map.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
uint8_t *guest;unsigned me1_trace_budget;
unsigned t65_notes,t65_heapwatch,t65_invalidates;
unsigned long long lift_vc_mock_filtered;
int t65_token_live(void) __attribute__((weak));
#define CHECK(x) do{if(!(x)){fprintf(stderr,"SUPPORT_FAIL %d %s\n",__LINE__,#x);abort();}}while(0)
static void unlocked(void){CHECK(!t65_token_live||!t65_token_live());}
void me1_memcpy_note(uint64_t n){(void)n;unlocked();++t65_notes;}
void me1_heapwatch_memcpy(uint64_t a,uint64_t b,uint64_t c){(void)a;(void)b;(void)c;unlocked();++t65_heapwatch;}
#ifndef T65_VULKAN
void lift_vc_invalidate_memory(uint64_t a,size_t n){(void)a;CHECK(n);unlocked();++t65_invalidates;}
#endif
void lift_hle_enter(void){unlocked();}void lift_hle_leave(void){unlocked();}
void lift_trace(const char*k,const char*n,uint64_t a,uint64_t b){(void)k;(void)n;(void)a;(void)b;unlocked();}
void lift_trace_hle(const char*n,uint64_t s,const uint64_t*a,uint64_t r){(void)n;(void)s;(void)a;(void)r;unlocked();}
void me1_log(const char*s,uint64_t v){(void)s;(void)v;}void me1_puts(const char*s){(void)s;}
int me1_current_slot(void){return 0;}



#define STUB(n) uint64_t n(void){fprintf(stderr,"UNEXPECTED %s\n",#n);abort();}
STUB(call_guest_cb) STUB(me1_key_create) STUB(me1_key_get) STUB(me1_key_set) STUB(me1_sema_create) STUB(me1_sema_signal) STUB(me1_sema_wait) STUB(me1_thread_create) STUB(me1_thread_detach) STUB(me1_thread_join) STUB(recomp_lookup_guest) STUB(me1_yield) STUB(me1_time_yield) STUB(me1_thread_exit) STUB(me1_sema_delete) STUB(lift_quota_tick) STUB(me1_switch_to) STUB(me1_threads_current_guest_fn)
const uint8_t toc_blob_start[1]={0},toc_blob_end[1]={0};const char filelist_start[1]={0},filelist_end[1]={0};

int me1_math_dispatch_frame(const char*n,const uint64_t*a,uint64_t*ret,uint64_t size,LiftHleResult*r){(void)n;(void)a;(void)ret;(void)size;(void)r;return 0;}

void lift_render_set_guest(const uint8_t*g,uint64_t n){(void)g;(void)n;}
void lift_render_set_sink(void*p,void*u){(void)p;(void)u;}
void me1_equeue_signal_flip(int32_t h,uint64_t a){(void)h;(void)a;abort();}
int64_t sh(uint64_t op,void*b){(void)op;(void)b;abort();}
int64_t host_sh_call(uint64_t op,uint64_t*b){(void)op;(void)b;abort();}
uint64_t lift_hle_limit;int lift_stop_on_placeholder;

int64_t t95_semihosting(uint64_t op,void*p){(void)op;(void)p;abort();}

unsigned long long t95_unused_clock(void){abort();}

int me1_has_runnable_other(void){abort();}
