/* Freestanding x86-64 guest: compare the x86 ZF/PF/CF results explicitly. */
extern void mini_mark(const char *message);
extern void mini_exit(int status) __attribute__((noreturn));

typedef unsigned int u32;
typedef unsigned long long u64;

static unsigned comiss_flags(float a, float b, int unordered) {
    unsigned char z, p, c;
    if (unordered) {
        __asm__ volatile("ucomiss %4,%3; setz %0; setp %1; setc %2"
                         : "=qm"(z), "=qm"(p), "=qm"(c) : "x"(a), "x"(b) : "cc");
    } else {
        __asm__ volatile("comiss %4,%3; setz %0; setp %1; setc %2"
                         : "=qm"(z), "=qm"(p), "=qm"(c) : "x"(a), "x"(b) : "cc");
    }
    return ((unsigned)z << 2) | ((unsigned)p << 1) | c;
}

static unsigned comisd_flags(double a, double b) {
    unsigned char z, p, c;
    __asm__ volatile("comisd %4,%3; setz %0; setp %1; setc %2"
                     : "=qm"(z), "=qm"(p), "=qm"(c) : "x"(a), "x"(b) : "cc");
    return ((unsigned)z << 2) | ((unsigned)p << 1) | c;
}

void _start(void) {
    union { u32 bits; float value; } nan32 = { .bits = 0x7fc00000u };
    union { u64 bits; double value; } nan64 = { .bits = 0x7ff8000000000000ull };
    static const unsigned expected[4] = {7, 4, 1, 0};
    static const char *const lines[4] = {
        "NAN ZF=1 PF=1 CF=1", "EQUAL ZF=1 PF=0 CF=0",
        "LESS ZF=0 PF=0 CF=1", "GREATER ZF=0 PF=0 CF=0"
    };
    float a32[4] = {nan32.value, 1.0f, 0.0f, 2.0f};
    double a64[4] = {nan64.value, 1.0, 0.0, 2.0};
    for (unsigned op = 0; op < 3; op++) {
        mini_mark(op == 0 ? "COMISS" : op == 1 ? "UCOMISS" : "COMISD");
        for (unsigned i = 0; i < 4; i++) {
            unsigned flags = op == 2 ? comisd_flags(a64[i], 1.0) : comiss_flags(a32[i], 1.0f, op == 1);
            if (flags != expected[i]) { mini_mark("FAIL flags"); mini_exit(1); }
            mini_mark(lines[i]);
        }
    }
    mini_mark("PASS mini-fcmp");
    mini_exit(0);
}
