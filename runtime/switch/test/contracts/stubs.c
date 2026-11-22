/* Test doubles for the isolated shim_ret harness (out/inv-runtime-contracts).
 * Only metadata/HLE symbols that lift_dispatch.7108b61.c and lift_threads.7108b61.c
 * reference are provided; neither file is modified. */
#include <stddef.h>
#include <stdint.h>
#include <string.h>
#include "import_map.h"
#include "lift_guest_arena.h"

typedef struct { uint64_t vaddr; uint32_t type; void (*fn)(void); const char *name; } import_slot;
typedef struct { const char *name; void *fn; } shim_entry;
typedef struct { uint64_t vaddr; const char *name; } obj_slot;

const import_slot import_slots[1] = {{0, 0, 0, 0}};
const unsigned import_slots_len = 0;
const shim_entry shim_table[1] = {{0, 0}};
const unsigned shim_table_len = 0;
const obj_slot me1_object_slots[1] = {{0, 0}};
const unsigned me1_object_slot_count = 0;

const char *me1_name_for(uint64_t site) {
    if (site == 0xA000u) return "sceKernelUsleep";   /* F_USLEEP + F_WAIT + F_SYNC */
    if (site == 0xB000u) return "sceTestDead";       /* ordinary HLE, no wait flags */
    return 0;
}
uint64_t me1_identity_for(uint64_t vaddr) { (void)vaddr; return 0; }
const Me1Import *me1_import_by_entry(uint64_t entry) { (void)entry; return 0; }
int me1_apply_function_imports(uint8_t *guest, size_t size) { (void)guest; (void)size; return 0; }

/* Executed HLE result: usleep returns 0; the second name returns a sentinel that a
 * trampoline would load from shim_ret after host_shim_hit returns. */
uint64_t hle_dispatch(const char *name, const uint64_t *a) {
    (void)a;
    if (name && strcmp(name, "sceTestDead") == 0) return 0xDEADull;
    return 0;
}

int lift_videoout_dispatch(const char *name, const uint64_t *a, uint64_t *ret) {
    (void)name; (void)a; (void)ret; return 0;
}
int lift_equeue_dispatch(const char *name, const uint64_t *a, uint64_t *ret) {
    (void)name; (void)a; (void)ret; return 0;
}
void lift_usleep_pause(void) { }          /* the NRO weak hook: no real sleep needed here */
void lift_trace(const char *kind, const char *name, uint64_t a, uint64_t b) {
    (void)kind; (void)name; (void)a; (void)b;
}
void lift_trace_hle(const char *name, uint64_t site, const uint64_t *a, uint64_t ret) {
    (void)name; (void)site; (void)a; (void)ret;
}
