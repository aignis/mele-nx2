#include <stdint.h>
#include <stdlib.h>
#include <stdio.h>
#include "hle_call.h"
#include "import_map.h"
uint8_t *guest;
int me1_current_slot(void){return -1;}
void lift_hle_enter(void){} void lift_hle_leave(void){}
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
int main(void){guest=calloc(1,4096);guest[0x40]=1;guest[0x50]=2;lift_fast_plt_base=0x1000;lift_fast_tbl_count=1;lift_fast_tbl[0]=(uintptr_t)lift_fast_memcmp;
for(unsigned mode=0;mode<2;mode++){lift_fast_hle_enabled=mode;uint64_t r=test_enter_trampoline(guest,0x1000,0x40,0x50,1);printf("mode=%u result=%llx\n",mode,(unsigned long long)r);if(r!=UINT64_MAX)return 1;}return 0;}
