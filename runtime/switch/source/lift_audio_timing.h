/* SPDX-License-Identifier: GPL-2.0-or-later */
#ifndef LIFT_AUDIO_TIMING_H
#define LIFT_AUDIO_TIMING_H
#include <stdint.h>
#ifdef __cplusplus
extern "C" {
#endif
/* Wall ns, not CPU time. outside: return-to-next resolved dispatch, same
 * native tag/guest/port (includes other guest/HLE work and scheduling).
 * dispatch: resolved dispatch-to-Audio3d entry; lock: Audio3d mutex wait.
 * body includes native; native includes full/mutex waits: never add subsets.
 * origin=0 means direct HLE, with no outer dispatch observation. */
typedef struct LiftAudioTiming {
 uint64_t start,entry,locked,end,outside,tag,site,seq,generation;
 uint64_t native_ns,full_ns,mutex_ns;
 unsigned port,op,bridged,phase,empty_index;
 int guest_slot,native_slot;
 struct LiftAudioTiming *previous;
} LiftAudioTiming;
unsigned lift_audio_timing_op(const char *);
void lift_audio_timing_dispatch_begin(LiftAudioTiming *,unsigned,unsigned,uint64_t);
void lift_audio_timing_dispatch_end(LiftAudioTiming *);
LiftAudioTiming *lift_audio_timing_hle_begin(LiftAudioTiming *,unsigned,unsigned);
void lift_audio_timing_locked(LiftAudioTiming *);
void lift_audio_timing_hle_end(LiftAudioTiming *);
void lift_audio_timing_native(unsigned,uint64_t,uint64_t);
void lift_audio_timing_wait(unsigned,int,uint64_t,uint64_t);
void lift_audio_timing_empty(unsigned,uint64_t);
#ifdef __cplusplus
}
#endif
#endif
