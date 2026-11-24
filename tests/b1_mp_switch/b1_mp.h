/* SPDX-License-Identifier: MIT */
#ifndef B1_MP_H
#define B1_MP_H
#include <stdint.h>
#ifdef __cplusplus
extern "C" {
#endif
enum { B1_MP_WEAK=0, B1_MP_RELEASE_ACQUIRE=1, B1_MP_FENCED=2 };
enum { B1_MP_OK=0, B1_MP_BAD_ORDER=1, B1_MP_INVALID=-1, B1_MP_UNAVAILABLE=-2,
       B1_MP_THREAD_ERROR=-3, B1_MP_TIMEOUT=-4, B1_MP_CORE_ERROR=-5,
       B1_MP_CLOCK_ERROR=-6, B1_MP_JOIN_ERROR=-7 };
typedef struct {
    uint64_t iterations; /* 0 => 10^9; otherwise 1..UINT64_MAX-1 */
    uint64_t timeout_ns; /* 0 => 600s; maximum 600s, includes startup */
    int mode;
    int writer_core, reader_core; /* negative => choose two available distinct cores */
} B1MPConfig;
typedef struct {
    int status, mode;
    uint32_t svc_result;
    uint64_t process_mask, thread_masks[2];
    int requested_cores[2], observed_start[2], observed_end[2];
    uint64_t requested_iterations, writer_completed, reader_completed;
    uint64_t bad, first_bad_iteration, first_bad_data, elapsed_ns;
} B1MPResult;
/* Standalone component: no applet, console, file, NRO or guest-runtime dependency.
 * Not reentrant with the same result pointer. Returns only after both workers
 * joined, except kernel join failure: stopped state is retained, never freed. */
int b1_mp_run(const B1MPConfig *config, B1MPResult *result);
#ifdef __cplusplus
}
#endif
#endif
