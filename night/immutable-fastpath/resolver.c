#include <assert.h>
#include <stdint.h>
#include <stddef.h>
#include <stdio.h>
typedef struct{uint64_t key;void(*fn)(void);} Row;
extern const Row recomp_dispatch_rows[];extern const size_t recomp_dispatch_count;
extern void *asm_resolve(uint64_t),*recomp_lookup_guest(uint64_t);
void recomp_note_target(uint64_t x,unsigned long n){(void)x;(void)n;}
int main(void){for(size_t i=0;i<recomp_dispatch_count;i++){
 uint64_t k=recomp_dispatch_rows[i].key;assert(asm_resolve(k)==(void*)recomp_dispatch_rows[i].fn);
 uint64_t absent=k+1;if(!recomp_lookup_guest(absent))assert(!asm_resolve(absent));
 absent=k^0x8000000000000000ULL;if(!recomp_lookup_guest(absent))assert(!asm_resolve(absent));}
 assert(!asm_resolve(0));assert(!asm_resolve(UINT64_MAX));puts("ASM_ALL_ROWS_ABSENT_ALIAS_PASS");}
