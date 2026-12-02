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
static uint64_t oracle(uint64_t a,uint64_t b,uint64_t n){if(a>=0xe0000000ull || n>0xe0000000ull-a || b>=0xe0000000ull || n>0xe0000000ull-b)return 0;for(uint64_t i=0;i<n;i++)if(guest[a+i]!=guest[b+i])return (uint64_t)(int64_t)((int)guest[a+i]-(int)guest[b+i]);return 0;}
static uint64_t checked(unsigned mode,uint64_t a,uint64_t b,uint64_t n){
 lift_fast_hle_enabled=mode;lift_fast_trace_left=0;unsigned f=lift_fast_hle_calls,sl=lift_hle_calls,l=locks,u=unlocks,h=hle_guard_hits;
 unsigned char *ctx=(unsigned char*)lift_guest_context_current();ctx[0x9c]=ctx[0x9d]=ctx[0x9e]=1;
 uint64_t expected=oracle(a,b,n);unsigned invalid=a>=0xe0000000ull || n>0xe0000000ull-a || b>=0xe0000000ull || n>0xe0000000ull-b;
 unsigned long long tier2=lift_tier2_counts[4];
 errno=77;uint64_t result=test_enter_trampoline(guest,0x1000,a,b,n);assert(errno==77);assert(result==expected);assert(hle_guard_hits==h+invalid);assert(lift_tier2_counts[4]==tier2+mode);for(unsigned j=0;j<7;j++)if(j!=4)assert(!lift_tier2_counts[j]);
 assert(lift_fast_hle_calls==f+mode && lift_hle_calls==sl+!mode);assert(locks==l+!mode && unlocks==u+!mode);
 assert(ctx[0x9c]==1 && ctx[0x9d]==1 && ctx[0x9e]==1);tests++;return result;
}
static void *owner(void *arg){(void)arg;for(unsigned i=0;i<32;i++)checked(1,0x40,0x50,1);assert(!hle_depth);return 0;}
static void pair(uint64_t a,uint64_t b,uint64_t n){uint8_t before[4096];memcpy(before,guest,4096);uint64_t s=checked(0,a,b,n),f=checked(1,a,b,n);assert(s==f && !memcmp(before,guest,4096));}
extern uint64_t call_guest_cb(void*,uint64_t,uint64_t,uint64_t,uint64_t,uint64_t,uint64_t);
extern void callback_memcmp(void);
int main(int argc,char **argv){
 assert(argc==2 && lift_terminal_init(argv[1],"T1816","paired"));
 guest=mmap(0,0xe0001000ull,PROT_NONE,MAP_PRIVATE|MAP_ANONYMOUS|MAP_NORESERVE,-1,0);assert(guest!=MAP_FAILED);assert(!mprotect(guest,4096,PROT_READ|PROT_WRITE));assert(!mprotect(guest+0xdffff000ull,4096,PROT_READ|PROT_WRITE));
 lift_fast_plt_base=0x1000;lift_fast_tbl_count=1;lift_fast_tbl[0]=(uintptr_t)lift_fast_memcmp;
 for(unsigned a=0;a<256;a++)for(unsigned b=0;b<256;b++){guest[0x40]=a;guest[0x50]=b;pair(0x40,0x50,1);}
 for(unsigned n=0;n<65;n++)for(unsigned k=0;k<=n;k++){memset(guest+0x200,0x77,80);memset(guest+0x300,0x77,80);if(k<n)guest[0x300+k]=0x78;pair(0x201,0x301,n);pair(0x200,0x200,n);pair(0x200,0x201,n);}
 guest[4095]=2;guest[0xdfffffff]=3;pair(4095,0xdfffffff,1);pair(4095,4095,1);pair(0xdfffffff,0xdfffffff,1);memset(guest+4032,0x33,64);memset(guest+768,0x33,64);pair(4032,768,64);pair(4095,0x40,0);pair(0xdfffffff,0x40,0);
 const uint64_t offsets[]={0,0xdfffffffull,0xe0000000ull,UINT64_MAX};const uint64_t lengths[]={0,1,2,0xe0000000ull,UINT64_MAX};
 for(unsigned a=0;a<4;a++)for(unsigned b=0;b<4;b++)for(unsigned n=0;n<5;n++){uint64_t x=offsets[a],y=offsets[b],z=lengths[n];int invalid=x>=0xe0000000ull || z>0xe0000000ull-x || y>=0xe0000000ull || z>0xe0000000ull-y;if(invalid || z<=1)pair(x,y,z);}
 int stats=0;lift_fast_heap_stats_ptr=&stats;guest[0x40]=1;guest[0x50]=2;
 for(unsigned gate=0;gate<5;gate++){
  lift_fast_hle_enabled=1;lift_fast_trace_left=0;lift_hle_limit=0;lift_fast_diag_block=0;stats=0;
  if(gate==0)lift_fast_hle_enabled=0;if(gate==1)lift_fast_trace_left=1;if(gate==2)lift_hle_limit=UINT32_MAX;if(gate==3)lift_fast_diag_block=1;if(gate==4)stats=1;
  unsigned f=lift_fast_hle_calls,sl=lift_hle_calls;assert(test_enter_trampoline(guest,0x1000,0x40,0x50,1)==UINT64_MAX);assert(lift_fast_hle_calls==f && lift_hle_calls==sl+1);
 }
 lift_fast_trace_left=lift_hle_limit=lift_fast_diag_block=0;stats=0;
 for(unsigned mode=0;mode<2;mode++){lift_fast_hle_enabled=mode;unsigned f=lift_fast_hle_calls,sl=lift_hle_calls;
  assert(call_guest_cb(callback_memcmp,(uintptr_t)guest,0x777,0x800,0x40,0x50,1)==UINT64_MAX);assert(lift_fast_hle_calls==f+mode && lift_hle_calls==sl+!mode);
 }
 lift_fast_hle_enabled=0;reentry_request=1;unsigned oldf=lift_fast_hle_calls,olds=lift_hle_calls;assert(test_enter_trampoline(guest,0x1000,0x40,0x50,1)==UINT64_MAX);assert(reentries==1 && !hle_depth && lift_fast_hle_calls==oldf+1 && lift_hle_calls==olds+1);
 for(unsigned i=0;i<2;i++){pthread_t t;assert(!pthread_create(&t,0,owner,0));assert(!pthread_join(t,0));}
 lift_terminal_record("paired_complete",0,0);
 printf("PAIRED_PASS tests=%u fast=%u slow=%u locks=%u unlocks=%u guards=%u callbacks=2 nested_reentry=1 native_TLS_owners=2 ABI_SIMD_NZCV_PFAF_GSP gates=5\n",tests,lift_fast_hle_calls,lift_hle_calls,locks,unlocks,hle_guard_hits);return 0;
}
