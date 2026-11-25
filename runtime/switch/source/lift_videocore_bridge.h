/* SPDX-License-Identifier: MIT */
#ifndef LIFT_VIDEOCORE_BRIDGE_H
#define LIFT_VIDEOCORE_BRIDGE_H
#include "lift_videocore_abi.h"
int lift_vc_bridge_start(void *window, uint32_t width, uint32_t height, void *guest, size_t guest_size);
/* Submit and drain synchronously; presentation is separate and occurs at flip.
 * Call without service locks. FIFO ownership pins the backend context through
 * drain/readmission; DCB/CCB descriptors and words are copied before guest idle.
 * Ordering is the ticket/completion linearization order, independent of when
 * the OS next schedules callers after their function return. */
int lift_vc_bridge_submit(const LiftVcSpan *dcb, uint32_t dcb_count,
                          const LiftVcSpan *ccb, uint32_t ccb_count,
                          uint32_t buffer_index, uint64_t flip_arg);
void lift_vc_bridge_stop(void);
/* Called before a GNM submit; takes copies while the guest still owns the input. */
int lift_vc_bridge_capture_submit(const char *name, const uint64_t *args,
                                  const uint8_t *guest, size_t guest_size);
void lift_vc_bridge_submit_failed(void);
#ifdef LIFT_VC_ASC_IMPORTS
int lift_vc_bridge_dispatch_compute(const char*,const uint64_t*,const uint8_t*,size_t,uint64_t*);
#endif
void lift_vc_bridge_attach(const uint8_t *guest, uint64_t size);

#endif
