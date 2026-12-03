/* SPDX-License-Identifier: MIT */
#ifndef LIFT_VIDEOCORE_BRIDGE_H
#define LIFT_VIDEOCORE_BRIDGE_H
#include "lift_videocore_abi.h"
int lift_vc_bridge_start(void *window, uint32_t width, uint32_t height, void *guest, size_t guest_size);
/* Capture and enqueue bounded owned batches; presentation synchronizes separately. */
int lift_vc_bridge_submit(const LiftVcSpan *dcb, uint32_t dcb_count,
                          const LiftVcSpan *ccb, uint32_t ccb_count,
                          uint32_t buffer_index, uint64_t flip_arg);
/* Diagnostic observer only. OFF until explicitly installed. The callback must
 * serialize all typed bytes before returning; it must not retain pointers or call
 * bridge/backend APIs. Storage is independent of CP ownership and freed on return.
 * This observes direct commands only: it is NOT a complete resource/IB capture.
 * A serializer must keep output partial until all memory/flip events are covered. */
typedef int (*LiftVcSubmitObserver)(void*, uint64_t sequence,
    const LiftVcSpan*, uint32_t, const LiftVcSpan*, uint32_t);
void lift_vc_bridge_observe(LiftVcSubmitObserver, void*);
int lift_vc_bridge_observation_failed(void);
/* OFF by default. Begin before init; end closes a diagnostic .partial only.
 * Does not attest IB/resource/store/GPU coverage. Return 0 means partial file
 * closed, NOT a complete capture. No backend calls or per-submit drains. */
int lift_vc_bridge_frame_begin(const char *path,const unsigned char f4_sha256[32],
                               const unsigned char backend_sha256[32]);
int lift_vc_bridge_frame_end(void);
/* Provisional T2554 sink hooks, not yet wired to actual backend/CP (T2552).
 * These never acquire bridge_lock or call backend. Borrowed bytes must remain
 * stable for frame_read; copied synchronously, with no pointer retained.
 * Cache epoch before work: late/stale/disabled hooks are ignored. Active errors
 * are sticky and prevent a clean END. Bind precedes reads/done. No reuse of a
 * (queue,ticket) in one epoch. CP_DONE is not GPU completion. */
uint64_t lift_vc_bridge_frame_epoch(void);
int lift_vc_bridge_frame_bind(uint64_t epoch,uint64_t submit,uint32_t queue,uint64_t ticket);
int lift_vc_bridge_frame_read(uint64_t epoch,uint32_t queue,uint64_t ticket,
    uint64_t site,uint64_t packet,uint64_t va,const void *bytes,size_t n);
int lift_vc_bridge_frame_done(uint64_t epoch,uint32_t queue,uint64_t ticket,uint64_t timeline);
void lift_vc_bridge_stop(void);
/* Called before a GNM submit; takes copies while the guest still owns the input. */
int lift_vc_bridge_capture_submit(const char *name, const uint64_t *args,
                                  const uint8_t *guest, size_t guest_size);
void lift_vc_bridge_submit_failed(void);
void lift_vc_bridge_attach(const uint8_t *guest, uint64_t size);

#endif
