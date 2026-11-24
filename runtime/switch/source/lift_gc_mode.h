/* SPDX-License-Identifier: GPL-2.0-or-later */
#ifndef LIFT_GC_MODE_H
#define LIFT_GC_MODE_H
#ifdef __cplusplus
extern "C" {
#endif
typedef struct { int enabled,source,error,initialized; } LiftGcMode;
/* Init once before guest activation; missing/invalid file defaults to enabled.
 * source: 0 default, 1 valid SD, 2 unavailable SD, 3 invalid SD. */
void lift_gc_mode_init(const char *path);
int lift_gc_preventive_enabled(void);
void lift_gc_mode_snapshot(LiftGcMode *out);
#ifdef __cplusplus
}
#endif
#endif
