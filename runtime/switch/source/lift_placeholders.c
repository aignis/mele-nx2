#include <switch.h>
#include <stdint.h>
#include <stdio.h>


#include <string.h>
/* Placeholders for symbols that on bare belong to the QEMU-side scheduler/dispatch
 * (threads.c/.S, guest_call.S, dispatch_guest.S) or to the GNM driver. Each logs once,
 * visibly, as LIFT_HLE_UNIMPL <symbol>, and returns a neutral value. To be rewritten
 * on libounce (decision #3); they are NOT the bare implementations. */
#define UNIMPL_ONCE(sym) do { static bool once_; if (!once_) { once_ = true; puts("LIFT_HLE_UNIMPL " sym); } } while (0)

void me1_yield(void) { UNIMPL_ONCE("me1_yield"); svcSleepThread(0); }
int me1_current_slot(void) { UNIMPL_ONCE("me1_current_slot"); return 0; }
int me1_thread_create(uint64_t fn, uint64_t arg) { (void)fn; (void)arg; UNIMPL_ONCE("me1_thread_create"); return -1; }
int me1_thread_join(int idx) { (void)idx; UNIMPL_ONCE("me1_thread_join"); return 0; }
int me1_thread_detach(int idx) { (void)idx; UNIMPL_ONCE("me1_thread_detach"); return 0; }
void me1_switch_to(int idx) { (void)idx; UNIMPL_ONCE("me1_switch_to"); }
int me1_key_create(void) { UNIMPL_ONCE("me1_key_create"); return 0; }
void me1_key_set(int key, uint64_t value) { (void)key; (void)value; UNIMPL_ONCE("me1_key_set"); }
uint64_t me1_key_get(int key) { (void)key; UNIMPL_ONCE("me1_key_get"); return 0; }
int me1_sema_create(int initial) { (void)initial; UNIMPL_ONCE("me1_sema_create"); return 0; }
int me1_sema_signal(int id) { (void)id; UNIMPL_ONCE("me1_sema_signal"); return 0; }
int me1_sema_wait(int id, int tries) { (void)id; (void)tries; UNIMPL_ONCE("me1_sema_wait"); return 0; }
void *recomp_lookup_guest(uint64_t rip) { (void)rip; UNIMPL_ONCE("recomp_lookup_guest"); return NULL; }
uint64_t call_guest_cb(void *fn, uint64_t base, uint64_t fs, uint64_t gsp, uint64_t rdi, uint64_t rsi, uint64_t rdx) {
    (void)fn; (void)base; (void)fs; (void)gsp; (void)rdi; (void)rsi; (void)rdx;
    UNIMPL_ONCE("call_guest_cb");
    return 0;
}
int me1_gnm_dispatch(const char *name, const uint64_t *a, uint64_t *ret) {
    (void)name; (void)a; (void)ret;
    UNIMPL_ONCE("me1_gnm_dispatch");
    return 0;
}
