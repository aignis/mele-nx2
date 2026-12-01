#pragma once
#include <stdint.h>
enum { LRS_MAIN=0,LRS_NATIVE=1,LRS_AUDIO=49,LRS_HEARTBEAT=50,LRS_SAMPLER=51,LRS_WATCHDOG=52,LRS_COUNT=128 };
#if defined(LIFT_SAFE_DISPATCH) && LIFT_SAFE_DISPATCH
#ifdef __cplusplus
extern "C" {
#endif
/* wait returns 1 only after actual OS exit, 0 pending, negative retained error.
 * close releases ONLY the exited thread handle, never application resources. */
typedef struct {void (*stop)(void *);int (*wait)(void *,uint64_t);int (*close)(void *);void *cookie;} LiftRealOps;
int lift_real_reserve(unsigned,uint64_t);
int lift_real_publish(unsigned,uint64_t,LiftRealOps);
int lift_real_cancel(unsigned,uint64_t);
void lift_real_fail(unsigned,uint64_t,int);
void lift_real_stop_all(void);
int lift_real_stopping(void);
int lift_real_poll(unsigned,uint64_t,uint64_t);
int lift_real_close(unsigned,uint64_t);
int lift_real_all_exited(void);
int lift_real_poll_all(void);
int lift_real_os_wait(void *,uint64_t);
int lift_real_os_close(void *);
void lift_audio_real_stop(void *);
int lift_audio_real_poll(void);
int lift_audio_real_close(void);
void lift_heartbeat_real_stop(void *);
int lift_heartbeat_real_poll(void);
int lift_heartbeat_real_close(void);
void lift_sampler_real_stop(void *);
int lift_sampler_real_poll(void);
int lift_sampler_real_close(void);
void lift_watchdog_real_stop(void *);
int lift_watchdog_real_poll(void);
int lift_watchdog_real_close(void);
#ifdef __cplusplus
}
#endif
#else
static inline int lift_real_stopping(void){return 0;}
#endif
