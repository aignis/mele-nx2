/* SPDX-License-Identifier: MIT */
#ifndef LIFT_THREAD_STATE_H
#define LIFT_THREAD_STATE_H
#include <stdint.h>
#ifdef __cplusplus
extern "C" {
#define LIFT_THREAD_TLS thread_local
#else
#define LIFT_THREAD_TLS _Thread_local
#endif
extern LIFT_THREAD_TLS unsigned lift_quota_left __attribute__((visibility("hidden")));
extern LIFT_THREAD_TLS unsigned lift_native_spin_left __attribute__((visibility("hidden")));
extern LIFT_THREAD_TLS unsigned lift_preemptive_mode __attribute__((visibility("hidden")));
/* Reserve with me1_thread_create, publish the guest handle, then launch.
 * ME1_NATIVE_THREADS=1 enables OS launch; default0 retains cooperative fibers.
 * Bind runs only at fresh OS-thread entry, outside live cooperative/HLE frames. */
int me1_threads_bind_current(int slot);
int me1_thread_launch(int slot);
int me1_thread_join_value(int slot,uint64_t *result);
int me1_native_threads_enabled(void);
int me1_native_main_start(void);
void me1_threads_complete_current(uint64_t result);
int me1_sema_wait_ns(int id,uint64_t timeout_ns);
int me1_thread_join_ns(int slot,uint64_t timeout_ns);
#undef LIFT_THREAD_TLS
#ifdef __cplusplus
}
#endif
#endif
