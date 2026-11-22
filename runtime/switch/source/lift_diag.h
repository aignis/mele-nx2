#pragma once

#if defined(__SWITCH__) && defined(LIFT_GFX)
#ifdef __cplusplus
extern "C" {
#endif
int lift_diag_enabled(void);
void lift_diag_toggle(void);
#ifdef __cplusplus
}
#endif
#else
static inline int lift_diag_enabled(void) { return 1; }
#endif

/* Gate the call site so formatting arguments are evaluated only when enabled. */
#define LIFT_DIAG_PRINTF(...) (lift_diag_enabled() ? printf(__VA_ARGS__) : 0)
#define LIFT_DIAG_PUTS(s) (lift_diag_enabled() ? puts(s) : 0)
