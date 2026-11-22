/* Executed reproduction of the shim_ret lifetime bug at 7108b61.
 *
 * Host AArch64 bench: real lift_threads.7108b61.c fibers (ctx_switch/call_guest_thread
 * from runtime/bare/threads.S) + real lift_dispatch.7108b61.c host_shim_hit.
 * A runs sceKernelUsleep(A[5]=0), which assigns shim_ret=0 and then me1_yield(); B crosses
 * its own HLE during that slice and assigns shim_ret=0xDEAD. The trampoline reads shim_ret
 * after host_shim_hit returns; this harness performs the same read into a_observed.
 *
 * Usage: test_shim_ret bug     -> PASS when a_observed == 0xDEAD (defect reproduced)
 *        test_shim_ret fixed   -> PASS when a_observed == 0      (patched copy)
 */
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "lift_guest_arena.h"

extern void me1_threads_init(uint64_t tls_base);
extern int me1_thread_create(uint64_t fn, uint64_t arg);
extern void me1_switch_to(int idx);
extern void me1_yield(void);
extern int me1_current_slot(void);
extern void host_shim_hit(const void *shim, uint64_t site);
extern uint64_t shim_args[38];
extern uint64_t shim_ret;

uint8_t *guest;
uint64_t shim_args[38];   /* normally trampoline.S: the guest register block */
uint64_t shim_ret;        /* normally trampoline.S: the HLE return the trampoline loads */
static uint64_t a_observed = 0xFFFFFFFFFFFFFFFFull, b_observed = 0;
static volatile int a_done, b_done;
static int order_n;
static const char *order[16];

static void mark(const char *s) {
    printf("ORDER %s slot=%d shim_ret=0x%llx\n", s, me1_current_slot(), (unsigned long long)shim_ret);
    if (order_n < 16) order[order_n++] = s;
}

static void fiber_a_body(void) {
    mark("A_enter");
    memset(shim_args, 0, 38 * sizeof shim_args[0]);
    shim_args[5] = 0;        /* RDI = 0 us: <= 1000, the post-yield pause path */
    shim_args[7] = 0x1000;   /* guest RSP (diagnostics only) */
    host_shim_hit((const void *)0x1111, 0xA000);
    a_observed = shim_ret;   /* what trampoline.S loads after _recomp_call_shim returns */
    mark("A_after_hle");
    a_done = 1;
}

static void fiber_b_body(void) {
    mark("B_enter");
    memset(shim_args, 0, 38 * sizeof shim_args[0]);
    shim_args[5] = 0;
    shim_args[7] = 0x1000;
    host_shim_hit((const void *)0x2222, 0xB000);
    b_observed = shim_ret;
    mark("B_after_hle");
    b_done = 1;
}

void *recomp_lookup_guest(uint64_t rip) {
    if (rip == 0x1000u) return (void *)fiber_a_body;
    if (rip == 0x2000u) return (void *)fiber_b_body;
    return 0;
}

int main(int argc, char **argv) {
    const int expect_fixed = (argc > 1 && strcmp(argv[1], "fixed") == 0);
    guest = calloc(1, 64u << 20);   /* TLS at 0x02FEF200 and stacks at 0x06000000 live here */
    if (!guest) { printf("SKIP no memory\n"); return 2; }
    me1_threads_init(0x02FEF000u);  /* LIFT_TLS_OFF */

    int a = me1_thread_create(0x1000u, 0);
    int b = me1_thread_create(0x2000u, 0);
    printf("SLOTS a=%d b=%d\n", a, b);
    if (a < 0 || b < 0) { printf("FAIL create\n"); return 2; }

    me1_switch_to(a);
    while (!a_done) me1_yield();    /* stay out of the way while A/B cooperate */
    while (!b_done) me1_yield();

    printf("A_OBSERVED=0x%llx B_OBSERVED=0x%llx\n", (unsigned long long)a_observed,
           (unsigned long long)b_observed);
    for (int i = 0; i < order_n; i++) printf("ORDER_SEQ %d %s\n", i, order[i]);
    const uint64_t want = expect_fixed ? 0u : 0xDEADull;
    const int ok = a_observed == want;
    printf("%s mode=%s a_observed=0x%llx expected=0x%llx\n",
           ok ? "PASS" : "FAIL", expect_fixed ? "fixed" : "bug",
           (unsigned long long)a_observed, (unsigned long long)want);
    return ok ? 0 : 1;
}
