/* SPDX-License-Identifier: GPL-2.0-or-later */
#ifndef LIFT_DIAG_MAIN_CPU_H
#define LIFT_DIAG_MAIN_CPU_H

#include <stddef.h>
#include <stdint.h>

#ifndef LIFT_DIAG_MAIN_CPU
#define LIFT_DIAG_MAIN_CPU 0
#endif

#ifndef LIFT_DIAG_INDIRECT_SAMPLE_MASK
#define LIFT_DIAG_INDIRECT_SAMPLE_MASK 255u
#endif

#ifdef __cplusplus
extern "C" {
#endif

typedef enum LiftDiagSubsys {
    LIFT_DIAG_SUBSYS_GNM_SUBMIT = 0,
    LIFT_DIAG_SUBSYS_SYNC_THREADS = 1,
    LIFT_DIAG_SUBSYS_MEMORY = 2,
    LIFT_DIAG_SUBSYS_AUDIO_PAD_FS = 3,
    LIFT_DIAG_SUBSYS_REST = 4,
    LIFT_DIAG_SUBSYS_COUNT = 5
} LiftDiagSubsys;

typedef enum LiftDiagSyncSubcat {
    LIFT_DIAG_SUBCAT_SYNC_UE3 = 0,
    LIFT_DIAG_SUBCAT_SYNC_GPU_FLIP = 1,
    LIFT_DIAG_SUBCAT_GNM_SUBMIT = 2,
    LIFT_DIAG_SUBCAT_SLEEP_YIELD = 3,
    LIFT_DIAG_SUBCAT_COUNT = 4
} LiftDiagSyncSubcat;

typedef enum LiftDiagWaitKind {
    LIFT_DIAG_WAIT_COND = 0,
    LIFT_DIAG_WAIT_EVENT_FLAG = 1,
    LIFT_DIAG_WAIT_SEMA = 2,
    LIFT_DIAG_WAIT_EQUEUE = 3,
    LIFT_DIAG_WAIT_KIND_COUNT = 4
} LiftDiagWaitKind;

#if LIFT_DIAG_MAIN_CPU

typedef struct LiftDiagHleFrame {
    uint64_t t0;
    uint64_t child_ticks;
    uint32_t reset_seq;
    uint8_t active;
    uint8_t depth_idx;
} LiftDiagHleFrame;

LiftDiagSubsys lift_diag_main_cpu_classify(const char *name);
uint64_t lift_diag_main_cpu_now_tick(void);
uint64_t lift_diag_main_cpu_freq_hz(void);
void lift_diag_main_cpu_session_reset(void);
void lift_diag_main_cpu_mark_tramo(unsigned tramo);
void lift_diag_main_cpu_snapshot_cpu(void);
void lift_diag_main_cpu_hle_enter(LiftDiagHleFrame *frame);
void lift_diag_main_cpu_hle_leave(const LiftDiagHleFrame *frame, uint64_t site,
                                  const char *name, LiftDiagSubsys subsys);
void lift_diag_main_cpu_fast_hle(uint64_t site, const void *fn_ptr,
                                 uint64_t t0, uint64_t t1);
int lift_diag_main_cpu_indirect_begin(uint64_t block, uint64_t *t0_out);
void lift_diag_main_cpu_indirect_end(uint64_t block, uint64_t t0);
void lift_diag_main_cpu_wait_record(uint64_t caller_pc, uint64_t timeout_us,
                                    LiftDiagWaitKind kind, int signaled,
                                    int timedout, uint64_t ticks);
void lift_diag_main_cpu_set_one_frame_thread_lag_ini(int val);
int lift_diag_main_cpu_dump(const char *json_path, void (*log_fn)(const char *));
int lift_diag_t21_cpu_dump(const char *json_path, void (*log_fn)(const char *));

#else

typedef struct LiftDiagHleFrame {
    uint8_t unused;
} LiftDiagHleFrame;

static inline LiftDiagSubsys lift_diag_main_cpu_classify(const char *name) {
    (void)name;
    return LIFT_DIAG_SUBSYS_REST;
}
static inline void lift_diag_main_cpu_session_reset(void) {}
static inline void lift_diag_main_cpu_mark_tramo(unsigned tramo) { (void)tramo; }
static inline void lift_diag_main_cpu_snapshot_cpu(void) {}
static inline void lift_diag_main_cpu_hle_enter(LiftDiagHleFrame *frame) {
    if (frame) frame->unused = 0;
}
static inline void lift_diag_main_cpu_hle_leave(const LiftDiagHleFrame *frame,
                                                uint64_t site, const char *name,
                                                LiftDiagSubsys subsys) {
    (void)frame; (void)site; (void)name; (void)subsys;
}
static inline void lift_diag_main_cpu_fast_hle(uint64_t site, const void *fn_ptr,
                                               uint64_t t0, uint64_t t1) {
    (void)site; (void)fn_ptr; (void)t0; (void)t1;
}
static inline int lift_diag_main_cpu_indirect_begin(uint64_t block, uint64_t *t0_out) {
    (void)block; (void)t0_out;
    return 0;
}
static inline void lift_diag_main_cpu_indirect_end(uint64_t block, uint64_t t0) {
    (void)block; (void)t0;
}
static inline void lift_diag_main_cpu_wait_record(uint64_t caller_pc, uint64_t timeout_us,
                                                  LiftDiagWaitKind kind, int signaled,
                                                  int timedout, uint64_t ticks) {
    (void)caller_pc; (void)timeout_us; (void)kind;
    (void)signaled; (void)timedout; (void)ticks;
}
static inline void lift_diag_main_cpu_set_one_frame_thread_lag_ini(int val) { (void)val; }
static inline int lift_diag_main_cpu_dump(const char *json_path,
                                          void (*log_fn)(const char *)) {
    (void)json_path; (void)log_fn;
    return 0;
}
static inline int lift_diag_t21_cpu_dump(const char *json_path,
                                         void (*log_fn)(const char *)) {
    (void)json_path; (void)log_fn;
    return 0;
}

#endif /* LIFT_DIAG_MAIN_CPU */

#ifdef __cplusplus
}
#endif

#endif /* LIFT_DIAG_MAIN_CPU_H */
