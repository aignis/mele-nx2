#include "api.h"
#include "hle_call.h"
#include "lift_sync.h"
#include "import_map.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
uint8_t *guest;unsigned me1_trace_budget;
unsigned t58_notes,t58_heapwatch,t58_invalidates;
int lift_vc_active=1;unsigned long long lift_vc_mock_filtered;
int t58_token_live(void) __attribute__((weak));
#define CHECK(x) do{if(!(x)){fprintf(stderr,"SUPPORT_FAIL %d %s\n",__LINE__,#x);abort();}}while(0)
static void unlocked(void){CHECK(!t58_token_live||!t58_token_live());}
void me1_memcpy_note(uint64_t n){(void)n;unlocked();++t58_notes;}
void me1_heapwatch_memcpy(uint64_t a,uint64_t b,uint64_t c){(void)a;(void)b;(void)c;unlocked();++t58_heapwatch;}
#ifndef T58_VULKAN
void lift_vc_invalidate_memory(uint64_t a,size_t n){(void)a;CHECK(n);unlocked();++t58_invalidates;}
#endif
int lift_vc_bridge_capture_submit(const char*n,const uint64_t*a,const uint8_t*g,size_t z){(void)n;(void)a;(void)g;(void)z;unlocked();return 0;}
void lift_vc_bridge_submit_failed(void){abort();}
void lift_hle_enter(void){unlocked();}void lift_hle_leave(void){unlocked();}
void lift_trace(const char*k,const char*n,uint64_t a,uint64_t b){(void)k;(void)n;(void)a;(void)b;unlocked();}
void lift_trace_hle(const char*n,uint64_t s,const uint64_t*a,uint64_t r){(void)n;(void)s;(void)a;(void)r;unlocked();}
const Me1Import me1_import_map[]={{0x1000,0,0,0,"vsnwprintf_s","vsnwprintf_s","vsnwprintf_s","vsnwprintf_s"},{0x1010,0,0,0,"vswprintf","vswprintf","vswprintf","vswprintf"},{0x1020,0,0,0,"vswprintf_s","vswprintf_s","vswprintf_s","vswprintf_s"},{0x1030,0,0,0,"swprintf","swprintf","swprintf","swprintf"},{0x1040,0,0,0,"swprintf_s","swprintf_s","swprintf_s","swprintf_s"},{0x1050,0,0,0,"vsnprintf","vsnprintf","vsnprintf","vsnprintf"},{0x1060,0,0,0,"vsprintf","vsprintf","vsprintf","vsprintf"},{0x1070,0,0,0,"vsnprintf_s","vsnprintf_s","vsnprintf_s","vsnprintf_s"},{0x1080,0,0,0,"sprintf","sprintf","sprintf","sprintf"},{0x1090,0,0,0,"snprintf","snprintf","snprintf","snprintf"},{0x10a0,0,0,0,"sprintf_s","sprintf_s","sprintf_s","sprintf_s"},{0x10b0,0,0,0,"printf","printf","printf","printf"},{0x10c0,0,0,0,"fprintf","fprintf","fprintf","fprintf"},{0x10d0,0,0,0,"wprintf","wprintf","wprintf","wprintf"}};
const size_t me1_import_map_count=14;
const Me1Import *me1_import_by_entry(uint64_t site){for(unsigned i=0;i<14;i++)if(me1_import_map[i].guest_entry==site)return me1_import_map+i;return 0;}
const char *me1_name_for(uint64_t site){const Me1Import*p=me1_import_by_entry(site);return p?p->resolved_name:0;}
uint64_t t58_site(const char*n){for(unsigned i=0;i<14;i++)if(!strcmp(n,me1_import_map[i].resolved_name))return me1_import_map[i].guest_entry;abort();}
typedef struct{uint64_t vaddr;uint32_t type;void(*fn)(void);const char*name;} Slot;const Slot import_slots[1]={0};const unsigned import_slots_len=0;
typedef struct{const char*name;void*fn;} Shim;const Shim shim_table[1]={0};const unsigned shim_table_len=0;
static char logs[2][32768];static size_t positions[2];
void t58_logs_clear(int model){positions[model]=0;logs[model][0]=0;}
const char*t58_logs(int model){return logs[model];}
void me1_log(const char*s,uint64_t v){(void)s;(void)v;unlocked();}
void me1_puts(const char*s){unlocked();int m=t58_model_running;size_t n=strlen(s);CHECK(n<sizeof logs[m]-positions[m]);memcpy(logs[m]+positions[m],s,n+1);positions[m]+=n;}

int me1_current_slot(void){return 0;}
int me1_math_dispatch_frame(const char*n,const uint64_t*a,uint64_t*r,uint64_t z,LiftHleResult*f){(void)n;(void)a;(void)r;(void)z;(void)f;return 0;}
int lift_videoout_dispatch(const char*n,const uint64_t*a,uint64_t*r){(void)n;(void)a;(void)r;return 0;}
int lift_equeue_dispatch(const char*n,const uint64_t*a,uint64_t*r){(void)n;(void)a;(void)r;return 0;}
#define STUB(n) uint64_t n(void){fprintf(stderr,"UNEXPECTED %s\n",#n);abort();}
STUB(host_sh_call) STUB(call_guest_cb) STUB(me1_key_create) STUB(me1_key_get) STUB(me1_key_set) STUB(me1_sema_create) STUB(me1_sema_signal) STUB(me1_sema_wait) STUB(me1_thread_create) STUB(me1_thread_detach) STUB(me1_thread_join) STUB(me1_gnm_dispatch) STUB(recomp_lookup_guest) STUB(me1_yield) STUB(me1_time_yield) STUB(me1_thread_exit) STUB(me1_sema_delete) STUB(lift_quota_tick) STUB(me1_switch_to) STUB(me1_threads_current_guest_fn)
const uint8_t toc_blob_start[1]={0},toc_blob_end[1]={0};const char filelist_start[1]={0},filelist_end[1]={0};
