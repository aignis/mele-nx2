/* Guest-side ARM64 ordering litmus; protected acquire/release variant is reserved for 4.2. */
typedef unsigned long long u64;
extern void mini_mark(const char *);
extern void mini_exit(int) __attribute__((noreturn));
extern int mini_thread_create(u64 *, void *, void *(*)(void *), void *);
extern int mini_thread_join(u64, void **);
#ifndef ITERATIONS
#define ITERATIONS 200000
#endif
#ifdef RELAXED
#define STORE __ATOMIC_RELAXED
#define LOAD __ATOMIC_RELAXED
#define MODE "relaxed"
#else
#define STORE __ATOMIC_SEQ_CST
#define LOAD __ATOMIC_SEQ_CST
#define MODE "TSO-control"
#endif
static unsigned payload, flag, ack, failures;
static volatile unsigned worker_progress;
#define WAIT_LIMIT 50000000u
static void *consumer(void *unused) {
    (void)unused;
<<<<<<< HEAD
=======
    mini_mark("WORKER native begin");
>>>>>>> integration/me1
    worker_progress=1;
    for (unsigned i=1;i<=ITERATIONS;i++) {
        unsigned spins=0;
        while (__atomic_load_n(&flag, LOAD) != i) {
            if (++spins==WAIT_LIMIT) { worker_progress=0x10000000u|i; return 0; }
        }
        if (__atomic_load_n(&payload, LOAD) != i) __atomic_add_fetch(&failures,1,__ATOMIC_RELAXED);
        __atomic_store_n(&ack, i, STORE);
        worker_progress=i+1;
    }
    return 0;
}
void _start(void) {
    u64 h=0;
    mini_mark("PUBLISH begin");
    mini_mark("MAIN before create");
    if (mini_thread_create(&h,0,consumer,0)) { mini_mark("FAIL create"); mini_exit(2); }
    mini_mark("MAIN after create");
    for (unsigned i=1;i<=ITERATIONS;i++) {
        __atomic_store_n(&payload,i,STORE);
        __atomic_store_n(&flag,i,STORE);
        unsigned spins=0;
        while (__atomic_load_n(&ack,LOAD)!=i) {
            if (++spins==WAIT_LIMIT) { mini_mark(worker_progress==0 ? "TIMEOUT worker publication" : "TIMEOUT worker/ack"); mini_exit(4); }
        }
    }
    if (mini_thread_join(h,0) || failures) mini_exit(3);
    mini_mark(MODE " PASS iterations=200000 failures=0 slot_reused=200000");
    mini_exit(0);
}
