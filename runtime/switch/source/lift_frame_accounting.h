/* SPDX-License-Identifier: MIT */
#pragma once
#include <stdint.h>
#include <stddef.h>
#ifdef __cplusplus
extern "C" {
#endif
enum {LF_REST,LF_TICKET,LF_GPU,LF_LOCK,LF_CONDITION,LF_SEMAPHORE,LF_TIMER,LF_SPIN,LF_EVENT,LF_FLIP,LF_JOIN,LF_IO,LF_KINDS};
typedef struct {uint64_t handle,tid,generation,ticks,frequency,wall_begin,wall_end;int32_t slot,role,rc;} LiftFrameThread;
int lift_threads_frame_one(uint32_t,int32_t,int32_t,uint64_t,LiftFrameThread*);
int lift_threads_frame_all(LiftFrameThread*,size_t);
int lift_threads_frame_main(LiftFrameThread*,int require_self);
void lift_frame_begin(uint64_t);
void lift_frame_cut(uint64_t,uint64_t);
void lift_frame_end(void);
const char* lift_frame_status_text(void);
void lift_frame_lifetime(int,int,uint64_t,uint32_t);
uint64_t lift_frame_wait_begin(unsigned) __attribute__((weak));
void lift_frame_wait_end(uint64_t) __attribute__((weak));
static inline uint64_t lf_enter(unsigned kind){return lift_frame_wait_begin?lift_frame_wait_begin(kind):0;}
static inline void lf_leave(uint64_t token){if(lift_frame_wait_end)lift_frame_wait_end(token);}
#ifdef __cplusplus
}
#include <mutex>
struct LiftFrameWaitScope {uint64_t token;explicit LiftFrameWaitScope(unsigned k):token(lf_enter(k)){}~LiftFrameWaitScope(){lf_leave(token);}};
struct LiftFrameLock {std::unique_lock<std::mutex> lock;explicit LiftFrameLock(std::mutex& m):lock(m,std::defer_lock){LiftFrameWaitScope s(LF_LOCK);lock.lock();}};
#endif
