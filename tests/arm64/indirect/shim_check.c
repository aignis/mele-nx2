#include <stdint.h>
_Alignas(16) unsigned char guest_stack[4096];
volatile uint64_t observed_rsp[2], direct_count, external_count;
extern uint64_t shim_args[], shim_ret;
extern uint64_t invoke_shim(uint64_t external);
static unsigned failures;

void host_shim_hit(void) { ++direct_count; shim_ret = 0x1234; }
void me1_dispatch_external_c(void) { ++external_count; shim_ret = 0x1234; }
static void output(const char *s) {
    volatile uint32_t *dr = (volatile uint32_t *)0x09000000;
    volatile uint32_t *fr = (volatile uint32_t *)0x09000018;
    while (*s) { while (*fr & (1u << 5)) {} *dr = (unsigned char)*s++; }
}
static void check(const char *name, uint64_t got, uint64_t expected) {
    if (got == expected) return;
    ++failures; output("FAIL "); output(name); output("\n");
}
static void run(const char *name, uint64_t external) {
    unsigned before = failures;
    output("BEGIN "); output(name); output("\n");
    check("RAX return", invoke_shim(external), 0x1234);
    check(external ? "external RSP 1" : "direct RSP 1", observed_rsp[0], 0x800);
    check(external ? "external RSP 2" : "direct RSP 2", observed_rsp[1], 0x800);
    output(name); output(before == failures ? ": PASS\n" : ": FAIL\n");
}
void test_main(void) {
    run("direct HLE", 0);
    run("external HLE", 1);
    check("direct callback count", direct_count, 2);
    check("external callback count", external_count, 2);
    uintptr_t a = (uintptr_t)shim_args, r = (uintptr_t)&shim_ret;
    check("snapshot overlaps shim_ret", r >= a && r < a + 72, 0);
    /* The callback writes shim_ret; that must not erase the ninth snapshot. */
    check("LR snapshot retained", shim_args[8] != 0x1234 && shim_args[8] != 0, 1);
    output(failures ? "RESULT: FAIL\n" : "RESULT: PASS\n");
    uint64_t block[2] = {0x20026, failures ? 1 : 0};
    register uint64_t op __asm__("x0") = 0x20;
    register uint64_t arg __asm__("x1") = (uint64_t)block;
    __asm__ volatile("hlt #0xf000" : "+r"(op), "+r"(arg) : : "memory");
    for (;;) { __asm__ volatile("wfi"); }
}
