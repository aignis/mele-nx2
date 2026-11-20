/* Freestanding x86-64 guest: locked operations on aligned and same-line misaligned data. */
extern void mini_mark(const char *message);
extern void mini_exit(int status) __attribute__((noreturn));
typedef unsigned int u32;
typedef unsigned long long u64;

static _Alignas(16) unsigned char storage[64];
typedef struct __attribute__((packed)) { u64 lo, hi; } Pair;

static int test32(unsigned char *p) {
    u32 old = 3, expected = 10, desired = 19;
    __asm__ volatile("movl $7,(%0)" :: "r"(p) : "memory");
    __asm__ volatile("lock xaddl %0,(%1)" : "+r"(old) : "r"(p) : "memory", "cc");
    if (old != 7) return 1;
    unsigned char ok;
    __asm__ volatile("lock cmpxchgl %3,(%2); sete %1"
                     : "+a"(expected), "=qm"(ok) : "r"(p), "r"(desired) : "memory", "cc");
    if (!ok || expected != 10) return 2;
    u32 got;
    __asm__ volatile("movl (%1),%0" : "=r"(got) : "r"(p) : "memory");
    return got == 19 ? 0 : 3;
}

static int test16(unsigned char *p) {
    u64 lo = 1, hi = 2;
    unsigned char ok;
    Pair *pair = (Pair *)(void *)p;
    pair->lo = lo; pair->hi = hi;
    __asm__ volatile("lock cmpxchg16b %1; sete %0"
                     : "=qm"(ok), "+m"(*pair), "+a"(lo), "+d"(hi)
                     : "b"(3ull), "c"(4ull) : "memory", "cc");
    return !ok || pair->lo != 3 || pair->hi != 4;
}

void _start(void) {
    mini_mark("ATOMIC aligned32 BEFORE");
    if (test32(storage)) { mini_mark("FAIL aligned32"); mini_exit(1); }
    mini_mark("ATOMIC aligned32 OK");
    mini_mark("ATOMIC unaligned32 BEFORE");
    if (test32(storage + 1)) { mini_mark("FAIL unaligned32"); mini_exit(1); }
    mini_mark("ATOMIC unaligned32 OK");
    mini_mark("CMPXCHG16B aligned BEFORE");
    if (test16(storage + 16)) { mini_mark("FAIL aligned16"); mini_exit(1); }
    mini_mark("CMPXCHG16B aligned OK");
#ifdef MINI_ATOMIC_FAULT_UNALIGNED16
    /* x86 requires 16-byte alignment for CMPXCHG16B: expected architectural fault. */
    mini_mark("CMPXCHG16B unaligned EXPECT_FAULT");
    (void)test16(storage + 1);
    mini_mark("FAIL unaligned16 did not fault");
    mini_exit(1);
#endif
    mini_mark("PASS mini-atomic");
    mini_exit(0);
}
