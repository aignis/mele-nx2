/* Compile-only SDK probe: emitted native Mutex/CondVar calls, never executed on host. */
#include "lift_sync.h"
#ifdef __cplusplus
extern "C"
#endif
int lift_sync_sdk_probe(LiftMutex *m,LiftCond *c) {
 int rc=lift_mutex_init(m,LIFT_LOCK_HEAP); if(rc) return rc;
 rc=lift_cond_init(c); if(rc) return rc;
 if(lift_mutex_try_lock(m)) lift_mutex_unlock(m);
 lift_mutex_lock(m);
 lift_cond_signal(c);lift_cond_broadcast(c);
 rc=lift_cond_wait_ns(c,m,0);lift_mutex_unlock(m);
 lift_cond_destroy(c);lift_mutex_destroy(m);return rc;
}
