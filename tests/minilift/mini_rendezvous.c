/* UE3-style two-fiber mutex/condition rendezvous using the runtime's pthread HLE. */
typedef unsigned long long u64;
extern void mini_mark(const char *message);
extern void mini_exit(int status) __attribute__((noreturn));
extern int mini_thread_create(u64 *handle, void *attr, void *(*fn)(void *), void *arg);
extern int mini_thread_join(u64 handle, void **result);
extern int mini_mutex_lock(u64 *mutex), mini_mutex_unlock(u64 *mutex);
extern int mini_cond_wait(u64 *cond, u64 *mutex), mini_cond_signal(u64 *cond);

static u64 mutex, condition, worker_handle;
static volatile unsigned state;

static void *worker(void *unused) {
    (void)unused;
    if (mini_mutex_lock(&mutex)) { mini_mark("FAIL worker lock"); mini_exit(1); }
    mini_mark("WORKER checking predicate");
    while (state != 1) {
        if (mini_cond_wait(&condition, &mutex)) { mini_mark("FAIL worker wait"); mini_exit(2); }
    }
    state = 2;
    if (mini_cond_signal(&condition) || mini_mutex_unlock(&mutex)) { mini_mark("FAIL worker signal"); mini_exit(3); }
    mini_mark("WORKER done");
    return 0;
}

void _start(void) {
    mini_mark("RENDEZVOUS begin");
    if (mini_thread_create(&worker_handle, 0, worker, 0)) { mini_mark("FAIL create"); mini_exit(4); }
    if (mini_mutex_lock(&mutex)) { mini_mark("FAIL main lock"); mini_exit(5); }
    state = 1;
    if (mini_cond_signal(&condition)) { mini_mark("FAIL main signal"); mini_exit(6); }
    while (state != 2) {
        mini_mark("MAIN cond_wait BEFORE");
        if (mini_cond_wait(&condition, &mutex)) { mini_mark("FAIL main wait"); mini_exit(7); }
        mini_mark("MAIN cond_wait OK");
    }
    if (mini_mutex_unlock(&mutex)) { mini_mark("FAIL main unlock"); mini_exit(8); }
    if (mini_thread_join(worker_handle, 0)) { mini_mark("FAIL join"); mini_exit(9); }
    if (state != 2) { mini_mark("FAIL state"); mini_exit(10); }
    mini_mark("PASS mini-rendezvous");
    mini_exit(0);
}
