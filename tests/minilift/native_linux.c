/* Native Linux-only reference for mini guests; lifted imports require a separate adapter. */
static long syscall3(long n, long a, long b, long c) {
    long ret;
    __asm__ volatile("syscall" : "=a"(ret) : "a"(n), "D"(a), "S"(b), "d"(c) : "rcx", "r11", "memory");
    return ret;
}
void mini_mark(const char *message) {
    unsigned long n = 0;
    while (message[n]) n++;
    syscall3(1, 1, (long)message, (long)n);
    syscall3(1, 1, (long)"\n", 1);
}
void mini_exit(int status) {
    syscall3(60, status, 0, 0);
    __builtin_unreachable();
}
