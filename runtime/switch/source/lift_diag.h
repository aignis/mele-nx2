#pragma once
#include <stdint.h>

enum LiftIncidentEvent {
    LIFT_IME_CLOSE_BEGIN, LIFT_IME_CLOSE_END, LIFT_IME_FINISH, LIFT_IME_TERM,
    LIFT_IME_PAD, LIFT_IME_FLIP, LIFT_IME_SINK
};
enum LiftIncidentSink {
    LIFT_SINK_NONE, LIFT_SINK_STOPPED, LIFT_SINK_BACKOFF, LIFT_SINK_THREAD_ERROR,
    LIFT_SINK_DROPPED, LIFT_SINK_FAILED, LIFT_SINK_OK
};

#if defined(__SWITCH__) && defined(LIFT_GFX)
#ifdef __cplusplus
extern "C" {
#endif
int lift_diag_enabled(void);
void lift_diag_toggle(void);
void lift_incident_note(enum LiftIncidentEvent event, uint32_t dialog, uint64_t a,
                        uint64_t b, uint64_t c);
void lift_incident_backoff(uint64_t flip, const char *phase, const char *cause);
void lift_incident_dump(void);
#ifdef __cplusplus
}
#endif
#else
static inline int lift_diag_enabled(void) { return 1; }
static inline void lift_incident_note(enum LiftIncidentEvent event, uint32_t dialog,
                                      uint64_t a, uint64_t b, uint64_t c) {
    (void)event; (void)dialog; (void)a; (void)b; (void)c;
}
#endif

/* Gate the call site so formatting arguments are evaluated only when enabled. */
#define LIFT_DIAG_PRINTF(...) (lift_diag_enabled() ? printf(__VA_ARGS__) : 0)
#define LIFT_DIAG_PUTS(s) (lift_diag_enabled() ? puts(s) : 0)
