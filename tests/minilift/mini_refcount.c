/* Intrusive reference count and one-time pointer exchange, as in UE cleanup paths. */
extern void mini_mark(const char *message);
extern void mini_exit(int status) __attribute__((noreturn));
typedef unsigned int u32;
static volatile u32 refs = 1;
static volatile unsigned long long payload = 0x123456789abcdef0ull;

static u32 add_refs(u32 delta) {
    __asm__ volatile("lock xaddl %0, %1" : "+r"(delta), "+m"(refs) :: "memory", "cc");
    return delta;
}
static unsigned long long take_payload(void) {
    unsigned long long value = 0;
    __asm__ volatile("xchgq %0, %1" : "+r"(value), "+m"(payload) :: "memory");
    return value;
}
void _start(void) {
    mini_mark("REFCOUNT begin");
    if (add_refs(1) != 1 || add_refs(1) != 2 || refs != 3) { mini_mark("FAIL acquire"); mini_exit(1); }
    mini_mark("REFCOUNT acquire OK");
    if (add_refs((u32)-1) != 3 || add_refs((u32)-1) != 2 || refs != 1) { mini_mark("FAIL release"); mini_exit(2); }
    mini_mark("REFCOUNT release OK");
    if (add_refs((u32)-1) != 1 || refs != 0 || take_payload() != 0x123456789abcdef0ull || take_payload() != 0) {
        mini_mark("FAIL final release"); mini_exit(3);
    }
    mini_mark("PASS mini-refcount");
    mini_exit(0);
}
