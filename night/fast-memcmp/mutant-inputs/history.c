#include <stdint.h>
int me1_current_slot(void){return -1;}
void me1_time_yield(unsigned long long v){(void)v;}
void lift_hle_enter(void){}
void lift_hle_leave(void){}
#include <stdlib.h>
#include <stdio.h>
#include <stddef.h>
#include "import_map.h"
uint8_t arena[64],*guest=arena;
const Me1Import me1_import_map[]={
 {0x1000,0,0,0,"a","a","memcpy","shared"},{0x1010,0,0,0,"b","b","wcscmp","shared"},
 {0x1020,0,0,0,"c","c","unknown","shared"},{0x1030,0,0,0,"d","d","memmove","shared"},
 {0x1040,0,0,0,"e","e","memset","shared"},
 {0x1050,0,0,0,"f","f","scePthreadGetthreadid","shared"},
 {0x1060,0,0,0,"g","g","sceKernelGetProcessTimeCounter","shared"},
 {0x1070,0,0,0,"h","h","memcmp","shared"},{0x1080,0,0,0,"i","i","strlen","shared"},
 {0x1090,0,0,0,"j","j","wcslen","shared"},{0x10a0,0,0,0,"k","k","realloc","shared"},
 {0x10b0,0,0,0,"l","l","calloc","shared"}};
const size_t me1_import_map_count=sizeof(me1_import_map)/sizeof(me1_import_map[0]);
typedef struct {uint64_t vaddr;uint32_t type;void(*fn)(void);const char*name;} import_slot;
const import_slot import_slots[1]={0}; const unsigned import_slots_len=0;
typedef struct {uint64_t vaddr;const char*name;} obj_slot;
const obj_slot me1_object_slots[1]={0};const unsigned me1_object_slot_count=0;
uint64_t me1_identity_for(uint64_t x){(void)x;return 0;}
int me1_apply_function_imports(uint8_t *g,size_t n){(void)g;(void)n;return 0;}
uint64_t lift_fast_heap_realloc(uint8_t *g,uint64_t a,uint64_t b,uint64_t c){(void)g;(void)a;(void)b;(void)c;return 0;}
uint64_t lift_fast_heap_calloc(uint8_t *g,uint64_t a,uint64_t b,uint64_t c){(void)g;(void)a;(void)b;(void)c;return 0;}
extern int lift_patch_imports(void);
extern uintptr_t lift_fast_tbl[]; extern uint64_t lift_fast_plt_base,lift_fast_tbl_count;
extern unsigned lift_fast_hle_enabled; unsigned hle_guard_hits;
#define CHECK(x) do{if(!(x)){printf("FAIL %d\n",__LINE__);return 1;}}while(0)
int main(void){
 setenv("ME1_FAST_HLE","1",1);unsetenv("ME1_FAST_TIER2");unsetenv("ME1_FAST_MEMCMP");CHECK(!lift_patch_imports());
 uintptr_t baseline[12];for(unsigned i=0;i<12;i++)baseline[i]=lift_fast_tbl[i];
 CHECK(!baseline[7]);
 const char *invalid[]={"","0","01","10","true","1 "," 1","-1","2"};
 for(unsigned k=0;k<sizeof(invalid)/sizeof(*invalid);k++){setenv("ME1_FAST_MEMCMP",invalid[k],1);CHECK(!lift_patch_imports());for(unsigned i=0;i<12;i++)CHECK(lift_fast_tbl[i]==baseline[i]);}
 setenv("ME1_FAST_MEMCMP","1",1);CHECK(!lift_patch_imports());
 for(unsigned i=0;i<12;i++)if(i!=7)CHECK(lift_fast_tbl[i]==baseline[i]);
 extern uint64_t lift_fast_memcmp(uint8_t*,uint64_t,uint64_t,uint64_t);CHECK(lift_fast_tbl[7]==(uintptr_t)lift_fast_memcmp);CHECK(!(lift_fast_tbl[7]&3));
 setenv("ME1_FAST_HLE","0",1);CHECK(!lift_patch_imports());CHECK(!lift_fast_hle_enabled);
 setenv("ME1_FAST_HLE","1",1);unsetenv("ME1_FAST_MEMCMP");CHECK(!lift_patch_imports());CHECK(!lift_fast_tbl[7]);
 setenv("ME1_FAST_TIER2","1",1);CHECK(!lift_patch_imports());for(unsigned i=5;i<12;i++)CHECK(lift_fast_tbl[i]);
 CHECK(!lift_fast_hle_enabled);
 puts("HISTORY_VETO_PASS SELECTOR_MATRIX_PASS default/off/exact1/invalid/global-veto/tier2-compatibility other11unchanged untagged");return 0;}
