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
const Me1Import me1_import_map[]={{0x1000,0,0,0,"x","x","strlen","_shim_unresolved_stub"}};
const size_t me1_import_map_count=1;
const Me1Import *me1_import_by_entry(uint64_t s){return s==0x1000?me1_import_map:0;}
const char *me1_name_for(uint64_t s){return s==0x1000?"strlen":0;}
const char *me1_name_for_nid(const char *n){return "strlen";}
typedef struct{uint64_t vaddr;uint32_t type;void(*fn)(void);const char*name;} import_slot;
const import_slot import_slots[]={{0x1000,0,_shim_unresolved_stub,"strlen"}}; const unsigned import_slots_len=1;
typedef struct{const char*name;void*fn;} shim_entry;
const shim_entry shim_table[]={{"strlen",_shim_unresolved_stub}}; const unsigned shim_table_len=1;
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
extern uint64_t lift_fast_strlen(uint8_t*,uint64_t,uint64_t,uint64_t);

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
extern void callback_strlen(void);
int __real_pthread_mutex_lock(pthread_mutex_t*);
int __real_pthread_mutex_unlock(pthread_mutex_t*);
int __wrap_pthread_mutex_lock(pthread_mutex_t *m){locks++;if(reentry_request){reentry_request=0;assert(hle_depth==1);lift_fast_hle_enabled=1;assert(call_guest_cb(callback_strlen,(uintptr_t)guest,0x777,0x900,0x40,0x50,1)==1);lift_fast_hle_enabled=0;reentries++;assert(hle_depth==1);}return __real_pthread_mutex_lock(m);}
int __wrap_pthread_mutex_unlock(pthread_mutex_t *m){unlocks++;return __real_pthread_mutex_unlock(m);}

extern int lift_patch_imports(void);
#ifndef ME1_FAST_STRLEN_DEFAULT
#define ME1_FAST_STRLEN_DEFAULT 0
#endif
static uint64_t fullwidth(uint8_t*g,uint64_t a,uint64_t b,uint64_t c){return UINT64_C(0x1ffffffff);}
static unsigned count;
static void init(const char*v){if(v)setenv("ME1_FAST_STRLEN",v,1);else unsetenv("ME1_FAST_STRLEN");assert(!lift_patch_imports());lift_fast_trace_left=0;}
static uint64_t check(unsigned active,uint64_t a,uint64_t expected,unsigned invalid,unsigned fallback){
 unsigned f=lift_fast_hle_calls,sl=lift_hle_calls,l=locks,u=unlocks,h=hle_guard_hits;unsigned long long tc=lift_tier2_counts[5];unsigned char*ctx=(unsigned char*)lift_guest_context_current();ctx[0x9c]=ctx[0x9d]=ctx[0x9e]=1;
 uint8_t before[4096];memcpy(before,guest,4096);errno=77;uint64_t r=test_enter_trampoline(guest,0x1000,a,0x1234,UINT64_MAX);assert(r==expected && errno==77 && !hle_depth && !memcmp(before,guest,4096));
 assert(lift_fast_hle_calls==f+active && lift_hle_calls==sl+(!active));assert(locks==l+!active && unlocks==u+!active);assert(hle_guard_hits==h+invalid && lift_tier2_counts[5]==tc+active);for(unsigned i=0;i<7;i++)if(i!=5)assert(!lift_tier2_counts[i]);assert(ctx[0x9c]==1 && ctx[0x9d]==1 && ctx[0x9e]==1);lift_terminal_record(fallback?"observed_fallback":"observed_call",0,0);count++;return r;
}
static void*owner(void*p){for(unsigned i=0;i<8;i++)check(1,64,1,0,0);return 0;}
int main(int argc,char**argv){assert(argc==2 && lift_terminal_init(argv[1],"T1833","strlen"));
 guest=mmap(0,0xe0002000ull,PROT_NONE,MAP_PRIVATE|MAP_ANONYMOUS|MAP_NORESERVE,-1,0);assert(guest!=MAP_FAILED);assert(!mprotect(guest,0x102000,PROT_READ|PROT_WRITE));assert(!mprotect(guest+0xdff00000ull,0x100000,PROT_READ|PROT_WRITE));
 setenv("ME1_FAST_HLE","1",1);unsetenv("ME1_FAST_TIER2");
 const char*values[]={0,"0","1","0",0,"","01","10","true","1 "," 1"};
 for(unsigned i=0;i<11;i++){const char*v=values[i];unsigned active=v?!strcmp(v,"1"):ME1_FAST_STRLEN_DEFAULT;
#ifdef ME1_HLE_HISTORY
 active=0;
#endif
 init(v);for(unsigned j=0;j<32;j++){memset(guest+64,0xff,64);guest[64+j]=0;check(active,64,j,0,0);}guest[0]=0;check(active,0,0,0,0);guest[0xdfffffff]=0;check(active,0xdfffffff,0,0,0);check(active,0xe0000000,0,1,0);check(active,UINT64_MAX,0,1,0);
 }
 init("1");
#ifdef ME1_HLE_HISTORY
 unsigned enabled=0;
#else
 unsigned enabled=1;
#endif
 for(unsigned a=1;a<16;a++){guest[64+a]=0;check(enabled,64+a,0,0,0);}
 memset(guest+4096,0x80,0x100000);guest[4096+0xfffff]=0;check(enabled,4096,0xfffff,0,0);guest[4096+0xfffff]=0xff;guest[4096+0x100000]=1;guest[4096+0x100001]=0;check(enabled,4096,0x100000,0,0);
 // No NUL in exact final cap: capped length; protected following page.
 memset(guest+0xdff00000,0xff,0x100000);check(enabled,0xdff00000,0x100000,0,0);
 // Body sentinel never reads past arena: protected page immediately after arena.
 assert(lift_fast_strlen(guest,0xdfffffff,0,0)==UINT64_MAX);
 // Padded nonproduction slow-domain fixture: preserve historical fallback once.
 assert(!mprotect(guest+0xe0000000,4096,PROT_READ|PROT_WRITE));guest[0xe0000000]=0;check(0,0xdfffffff,1,0,1);
 guest[64]=0x80;guest[65]=0;
 setenv("ME1_FAST_HLE","0",1);init("1");assert(!lift_fast_hle_enabled);check(0,64,1,0,0);setenv("ME1_FAST_HLE","1",1);
 int stats=0;for(unsigned gate=0;gate<5;gate++){init("1");lift_fast_heap_stats_ptr=&stats;lift_hle_limit=lift_fast_diag_block=stats=0;if(gate==0)lift_fast_hle_enabled=0;if(gate==1)lift_fast_trace_left=1;if(gate==2)lift_hle_limit=UINT32_MAX;if(gate==3)lift_fast_diag_block=1;if(gate==4)stats=1;check(0,64,1,0,0);}
 stats=lift_hle_limit=lift_fast_diag_block=0;init("1");
 for(unsigned mode=0;mode<2;mode++){lift_fast_hle_enabled=mode;assert(call_guest_cb(callback_strlen,(uintptr_t)guest,0x777,0x800,64,0,0)==1);}
 lift_fast_hle_enabled=0;reentry_request=1;assert(test_enter_trampoline(guest,0x1000,64,0,0)==1);assert(reentries==1 && !hle_depth);
#ifndef ME1_HLE_HISTORY
 init("1");for(unsigned i=0;i<2;i++){pthread_t t;assert(!pthread_create(&t,0,owner,0));assert(!pthread_join(t,0));}
#endif
 // Full-width non-sentinel value distinguishes truncating comparison mutants.
 lift_fast_hle_enabled=1;lift_fast_tbl[0]=((uintptr_t)fullwidth)|1;unsigned oldslow=lift_hle_calls;assert(test_enter_trampoline(guest,0x1000,64,0,0)==UINT64_C(0x1ffffffff));assert(lift_hle_calls==oldslow);
 lift_terminal_record("strlen_complete",0,0);printf("STRLEN_BRIDGE_PASS cases=%u fast=%u slow=%u guards=%u callbacks=2 nested=1 TLS=2 ABI_SIMD_NZCV_PFAF_GSP gates5 fallback_padded\n",count,lift_fast_hle_calls,lift_hle_calls,hle_guard_hits);return 0;}
