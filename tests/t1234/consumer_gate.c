/* T1234: real production producer/consumer objects, Linux harness only. */
#include <stdint.h>
#include <stddef.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "imports_gen.h"
#include "import_map.h"
#include "expected_rows.h"
uint8_t *guest;
const Me1Import me1_import_map[1] = {{0}};
const size_t me1_import_map_count = 0;
const unsigned me1_object_slot_count = 0;
const struct { uint64_t vaddr; const char *name; } me1_object_slots[1] = {{0}};
static unsigned cursor,selected,applied;
int lift_diag_enabled(void) { return 0; }
/* Fast dispatch is outside this gate: its import map is empty; trap if called. */
#define TRAP_FAST(name) uint64_t name(uint8_t*g,uint64_t a,uint64_t b,uint64_t c) { (void)g;(void)a;(void)b;(void)c;abort(); }
TRAP_FAST(lift_fast_memcmp)
TRAP_FAST(lift_fast_memcpy)
TRAP_FAST(lift_fast_memmove)
TRAP_FAST(lift_fast_memset)
TRAP_FAST(lift_fast_strlen)
TRAP_FAST(lift_fast_wcslen)
TRAP_FAST(lift_fast_wcscmp)
TRAP_FAST(lift_fast_threadid)
TRAP_FAST(lift_fast_timecounter)
static uint64_t identity(uint64_t v) { return UINT64_C(0x1a00000000000000) ^ v; }
uint64_t me1_identity_for(uint64_t v) {
    while (cursor < EXPECTED_COUNT && expected[cursor].type != 7) cursor++;
    if (cursor == EXPECTED_COUNT || expected[cursor].vaddr != v) abort();
    cursor++; selected++;
    return identity(v);
}
int me1_apply_function_imports(uint8_t *g, uint64_t n) {
    if (g != guest || n < EXPECTED_MAX_ADDRESS + 8) abort();
    applied++; return 19;
}
int lift_patch_imports(void);
int main(void) {
    if (import_slots_len != EXPECTED_COUNT) return 1;
    for (unsigned i=0; i<import_slots_len; i++) {
        if (import_slots[i].vaddr != expected[i].vaddr) return 2;
        if (import_slots[i].type != expected[i].type) return 3;
        if (!import_slots[i].fn || strcmp(import_slots[i].name,expected[i].name)) return 4;
    }
    guest=calloc(1,EXPECTED_MAX_ADDRESS+8);if(!guest)return 5;
    if(lift_patch_imports()!=19 || applied!=1 || selected!=EXPECTED_SELECTED)return 6;
    for(unsigned i=0;i<EXPECTED_COUNT;i++) if(expected[i].type==7) {
        uint64_t got; memcpy(&got,guest+expected[i].vaddr,8);
        if(got!=identity(expected[i].vaddr))return 7;
    }
    free(guest);
    printf("PASS real rows=%u selected_type7=%u actual_consumer=lift_patch_imports\n",EXPECTED_COUNT,selected);
    return 0;
}
