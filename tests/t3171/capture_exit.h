/* SPDX-License-Identifier: MIT
 * Integration contract for runtime_lift idle loop; automatic opt-in is external.
 * Poll writers without blocking input/render. done means every owned FILE closed,
 * never merely capture_enabled==0. Keep first error even if later closes succeed.
 */
#ifndef T3171_CAPTURE_EXIT_H
#define T3171_CAPTURE_EXIT_H
#include <stdint.h>
typedef struct {unsigned requested,finished,shown;int cause;uint64_t visible_since;} CaptureExit;
static inline int capture_exit_poll(CaptureExit *s,uint64_t now,int requested,
 int all_closed,int error,int rendered_final){
 if(!s->requested && !requested)return 0;
 s->requested=1;
 if(error && !s->cause)s->cause=error;
 if(!all_closed)return 0;
 s->finished=1;
 /* Caller must publish final status including cause before rendering it. */
 if(!rendered_final)return 0;
 if(!s->shown){s->shown=1;s->visible_since=now;return 0;}
 return now>=s->visible_since && now-s->visible_since>=2000;
}
#endif
