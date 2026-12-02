#include <stdint.h>
#include <stdlib.h>
#include <string.h>
#include <stdio.h>
#include "hle_call.h"
#include "import_map.h"
uint8_t *guest;
int me1_current_slot(void){return -1;}
static _Thread_local unsigned hle_depth;
void lift_hle_enter(void){hle_depth++;} void lift_hle_leave(void){if(!hle_depth)abort();hle_depth--;}
void me1_time_yield(uint64_t a){(void)a;}
void _shim_unresolved_stub(void){}
const Me1Import me1_import_map[]={{0x1000,0,0,0,"x","x","memcmp","_shim_unresolved_stub"}};
const size_t me1_import_map_count=1;
const Me1Import *me1_import_by_entry(uint64_t s){return s==0x1000?me1_import_map:0;}
const char *me1_name_for(uint64_t s){return s==0x1000?"memcmp":0;}
const char *me1_name_for_nid(const char *n){return "memcmp";}
typedef struct{uint64_t vaddr;uint32_t type;void(*fn)(void);const char*name;} import_slot;
const import_slot import_slots[]={{0x1000,0,_shim_unresolved_stub,"memcmp"}}; const unsigned import_slots_len=1;
typedef struct{const char*name;void*fn;} shim_entry;
const shim_entry shim_table[]={{"memcmp",_shim_unresolved_stub}}; const unsigned shim_table_len=1;
typedef struct{uint64_t vaddr;const char*name;} obj_slot;
const obj_slot me1_object_slots[1]={0};const unsigned me1_object_slot_count=0;
uint64_t me1_identity_for(uint64_t a){return a;}
int me1_apply_function_imports(uint8_t*g,size_t n){return 0;}
void lift_trace(const char*k,const char*n,uint64_t a,uint64_t b){}
void lift_trace_hle(const char*n,uint64_t s,const uint64_t*a,uint64_t r){}
void lift_stub_hit(const char*n){abort();}
uint64_t test_enter_trampoline(uint8_t*,uint64_t,uint64_t,uint64_t,uint64_t);
extern unsigned lift_fast_hle_enabled;
extern uintptr_t lift_fast_tbl[];
extern uint64_t lift_fast_plt_base,lift_fast_tbl_count;
extern uint64_t lift_fast_memcmp(uint8_t*,uint64_t,uint64_t,uint64_t);

#include <assert.h>
#include <errno.h>
#include <sys/mman.h>
#include <pthread.h>
#include "guest_context.h"
extern unsigned lift_fast_hle_calls,lift_hle_calls,lift_fast_trace_left,lift_hle_limit,lift_fast_diag_block;
extern unsigned hle_guard_hits;
extern unsigned long long lift_tier2_counts[7];
extern int *lift_fast_heap_stats_ptr;
extern int lift_terminal_init(const char*,const char*,const char*);
extern void lift_terminal_record(const char*,const void*,size_t);
static unsigned locks,unlocks,tests,reentry_request,reentries;
extern uint64_t call_guest_cb(void*,uint64_t,uint64_t,uint64_t,uint64_t,uint64_t,uint64_t);
extern void callback_memcmp(void);
int __real_pthread_mutex_lock(pthread_mutex_t*);
int __real_pthread_mutex_unlock(pthread_mutex_t*);
int __wrap_pthread_mutex_lock(pthread_mutex_t *m){locks++;if(reentry_request){reentry_request=0;assert(hle_depth==1);lift_fast_hle_enabled=1;assert(call_guest_cb(callback_memcmp,(uintptr_t)guest,0x777,0x900,0x40,0x50,1)==UINT64_MAX);lift_fast_hle_enabled=0;reentries++;assert(hle_depth==1);}return __real_pthread_mutex_lock(m);}
int __wrap_pthread_mutex_unlock(pthread_mutex_t *m){unlocks++;return __real_pthread_mutex_unlock(m);}

extern int lift_patch_imports(void);
static unsigned cases;
static void check_call(unsigned active,uint64_t a,uint64_t b,uint64_t n,uint64_t expected,unsigned invalid){
 unsigned f=lift_fast_hle_calls,sl=lift_hle_calls,l=locks,u=unlocks,h=hle_guard_hits;unsigned long long tc=lift_tier2_counts[4];unsigned char *ctx=(unsigned char*)lift_guest_context_current();ctx[0x9c]=ctx[0x9d]=ctx[0x9e]=1;
 errno=77;assert(test_enter_trampoline(guest,0x1000,a,b,n)==expected);assert(errno==77 && !hle_depth);assert(lift_fast_hle_calls==f+active && lift_hle_calls==sl+!active);assert(locks==l+!active && unlocks==u+!active);assert(hle_guard_hits==h+invalid && lift_tier2_counts[4]==tc+active);for(unsigned i=0;i<7;i++)if(i!=4)assert(!lift_tier2_counts[i]);assert(ctx[0x9c]==1 && ctx[0x9d]==1 && ctx[0x9e]==1);cases++;
}
static void init(const char*value){if(value)setenv("ME1_FAST_MEMCMP",value,1);else unsetenv("ME1_FAST_MEMCMP");assert(!lift_patch_imports());lift_fast_trace_left=0;}
int main(int argc,char**argv){assert(argc==2 && lift_terminal_init(argv[1],"T1828","activation"));guest=calloc(1,4096);assert(guest);setenv("ME1_FAST_HLE","1",1);unsetenv("ME1_FAST_TIER2");
 const char *values[]={0,"0","1","0",0,"","01","10","true","1 "," 1"};
 for(unsigned i=0;i<sizeof(values)/sizeof(*values);i++){
  const char*v=values[i];unsigned selected=v?(!strcmp(v,"1")):
#if defined(ME1_FAST_MEMCMP_DEFAULT) && ME1_FAST_MEMCMP_DEFAULT
  1;
#else
  0;
#endif
  init(v);assert((lift_fast_tbl[0]!=0)==selected);if(selected)assert(lift_fast_tbl[0]==(uintptr_t)lift_fast_memcmp);assert(lift_fast_plt_base==0x1000 && lift_fast_tbl_count==1);
#ifdef ME1_HLE_HISTORY
  unsigned active=0;assert(!lift_fast_hle_enabled);
#else
  unsigned active=selected;assert(lift_fast_hle_enabled);
#endif
  guest[64]=1;guest[80]=2;check_call(active,64,80,1,UINT64_MAX,0);guest[64]=255;guest[80]=1;check_call(active,64,80,1,254,0);check_call(active,64,64,1,0,0);check_call(active,64,80,0,0,0);check_call(active,UINT64_MAX,80,0,0,1);check_call(active,64,80,UINT64_MAX,0,1);
  lift_terminal_record("activation_state",v,v?strlen(v):0);
 }
 init("1");int stats=0;lift_fast_heap_stats_ptr=&stats;
 for(unsigned gate=0;gate<5;gate++){
  init("1");lift_fast_heap_stats_ptr=&stats;lift_hle_limit=lift_fast_diag_block=stats=0;
  if(gate==0)lift_fast_hle_enabled=0;if(gate==1)lift_fast_trace_left=1;if(gate==2)lift_hle_limit=UINT32_MAX;if(gate==3)lift_fast_diag_block=1;if(gate==4)stats=1;
  guest[64]=1;guest[80]=2;check_call(0,64,80,1,UINT64_MAX,0);
 }
 lift_hle_limit=lift_fast_diag_block=stats=0;init("0");check_call(0,64,80,1,UINT64_MAX,0);assert(!lift_fast_tbl[0]);lift_terminal_record("activation_complete",0,0);
 printf("ACTIVE_BRIDGE_PASS cases=%u fast=%u slow=%u guards=%u explicit0_restores_OFF gates5 tier2_other6_zero history_checked\n",cases,lift_fast_hle_calls,lift_hle_calls,hle_guard_hits);return 0;}
