/* SPDX-License-Identifier: MIT */
#ifndef LIFT_HEAP_GATE_H
#define LIFT_HEAP_GATE_H
#include "lift_sync.h"
/* Exclusive host ownership, with no mutex retained while waiting on GPU memory.
 * Every observer/mutator of a domain enters this gate. Top queries publish
 * separately through atomics and never enter it recursively. */
typedef struct {LiftCond changed;int ready,busy;} LiftHeapGate;
static inline void lift_heap_gate_enter(LiftHeapGate *gate,LiftMutex *mutex){
 lift_sync_assert_unlocked();lift_mutex_lock(mutex);
 LiftCond *changed=lift_cond_ensure(&gate->changed,&gate->ready);
 while(gate->busy)if(lift_cond_wait_ns(changed,mutex,UINT64_MAX))abort();
 gate->busy=1;lift_mutex_unlock(mutex);
}
static inline void lift_heap_gate_leave(LiftHeapGate *gate,LiftMutex *mutex){
 lift_sync_assert_unlocked();lift_mutex_lock(mutex);if(!gate->busy)abort();gate->busy=0;
 lift_cond_broadcast(lift_cond_ensure(&gate->changed,&gate->ready));lift_mutex_unlock(mutex);
}
#endif
