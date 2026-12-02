#include <stdint.h>
volatile uint64_t lookup_clobber, lookup_count, target_count, external_count;
volatile uint64_t external_target, sp_before, sp_after, seen[11];
extern uint64_t invoke_call(uint64_t address);
extern uint64_t invoke_jump(uint64_t address);
static unsigned failures;

static void puts_uart(const char *s) {
    volatile uint32_t *dr = (volatile uint32_t *)0x09000000;
    volatile uint32_t *fr = (volatile uint32_t *)0x09000018;
    while (*s) { while (*fr & (1u << 5)) { } *dr = (unsigned char)*s++; }
}
static void hex(uint64_t value) {
    static const char digits[] = "0123456789abcdef";
    int i;
    char out[19]; out[0] = '0'; out[1] = 'x'; out[18] = 0;
    for (i = 0; i < 16; ++i) out[i + 2] = digits[(value >> (60 - i * 4)) & 15];
    puts_uart(out);
}
static void check(const char *name, uint64_t got, uint64_t expected) {
    if (got == expected) return;
    ++failures; puts_uart("FAIL "); puts_uart(name); puts_uart(" got="); hex(got);
    puts_uart(" want="); hex(expected); puts_uart("\n");
}
static void state(void) {
    static const uint64_t want[] = {8, 9, 12, 24, 23, 26, 27, 28, 0x55, 0x66, 0x60000000};
    unsigned i;
    for (i = 0; i < 11; ++i) check("live guest state", seen[i], want[i]);
    check("host SP balanced", sp_after, sp_before);
}
static void run(const char *name, int jump, uint64_t address, uint64_t result, uint64_t clobber) {
    unsigned before = failures;
    uint64_t got;
    puts_uart("BEGIN "); puts_uart(name); puts_uart("\n");
    lookup_clobber = clobber;
    got = jump ? invoke_jump(address) : invoke_call(address);
    check("RAX return", got, result);
    state();
    puts_uart(name); puts_uart(before == failures ? ": PASS\n" : ": FAIL\n");
}
static void finish(unsigned code) {
    uint64_t block[2] = {0x20026, code};
    register uint64_t op __asm__("x0") = 0x20; /* SYS_EXIT_EXTENDED */
    register uint64_t arg __asm__("x1") = (uint64_t)block;
    __asm__ volatile("hlt #0xf000" : "+r"(op), "+r"(arg) : : "memory");
    for (;;) { __asm__ volatile("wfi"); }
}
void test_main(void) {
    run("call 1", 0, 0x100, 0x1234, 0);
    run("call 2", 0, 0x100, 0x1234, 0);
    run("call volatile lookup", 0, 0x100, 0x1234, 1);
    run("tail jump volatile lookup", 1, 0x100, 0x1234, 1);
    run("call external fallback", 0, 0x333, 0xbeef, 1);
    check("external guest identity", external_target, 0x333);
    run("jump external fallback", 1, 0x333, 0xbeef, 1);
    check("external guest identity", external_target, 0x333);
    run("nested call", 0, 0x200, 0x1235, 1);
    check("lookup count", lookup_count, 8);
    check("target count", target_count, 5);
    check("external count", external_count, 2);
    puts_uart(failures ? "RESULT: FAIL\n" : "RESULT: PASS\n");
    finish(failures ? 1 : 0);
}
