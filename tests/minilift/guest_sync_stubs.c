/* Replaced by the lifted import veneers; executing a native stub is an error. */
typedef unsigned long long u64;
#define STUB __attribute__((noinline, used))
STUB int mini_thread_create(u64 *h, void *a, void *(*fn)(void *), void *v) { (void)h; (void)a; (void)fn; (void)v; __builtin_trap(); }
STUB int mini_thread_join(u64 h, void **r) { (void)h; (void)r; __builtin_trap(); }
STUB int mini_mutex_lock(u64 *m) { (void)m; __builtin_trap(); }
STUB int mini_mutex_unlock(u64 *m) { (void)m; __builtin_trap(); }
STUB int mini_cond_wait(u64 *c, u64 *m) { (void)c; (void)m; __builtin_trap(); }
STUB int mini_cond_signal(u64 *c) { (void)c; __builtin_trap(); }
