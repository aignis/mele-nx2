/* Replaced by the lifted import veneers; executing a native stub is an error. */
typedef unsigned long long u64;
#define STUB __attribute__((noinline, used))
STUB int mini_thread_create(u64 *h, void *a, void *(*fn)(void *), void *v) { (void)h; (void)a; (void)fn; (void)v; __builtin_trap(); }
STUB int mini_thread_join(u64 h, void **r) { (void)h; (void)r; __builtin_trap(); }
STUB int mini_mutex_lock(u64 *m) { (void)m; __builtin_trap(); }
STUB int mini_mutex_unlock(u64 *m) { (void)m; __builtin_trap(); }
STUB int mini_cond_wait(u64 *c, u64 *m) { (void)c; (void)m; __builtin_trap(); }
STUB int mini_cond_signal(u64 *c) { (void)c; __builtin_trap(); }
STUB int mini_screate(unsigned *p,const char *n,int a,int i,int m,void *o){(void)p;(void)n;(void)a;(void)i;(void)m;(void)o;__builtin_trap();}
STUB int mini_swait(int s,int n,void *t){(void)s;(void)n;(void)t;__builtin_trap();}
STUB int mini_ssignal(int s,int n){(void)s;(void)n;__builtin_trap();}
STUB int ev_create(u64 *p,const char *n,int a,u64 b,void *o){(void)p;(void)n;(void)a;(void)b;(void)o;__builtin_trap();}
STUB int ev_wait(u64 h,u64 p,int m,u64 *r,void *t){(void)h;(void)p;(void)m;(void)r;(void)t;__builtin_trap();}
STUB int ev_set(u64 h,u64 b){(void)h;(void)b;__builtin_trap();}
