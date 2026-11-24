/* SPDX-License-Identifier: GPL-2.0-or-later */
#ifndef LIFT_SESSION_H
#define LIFT_SESSION_H
#include <stdint.h>
#include <stddef.h>
#include "lift_trace_sink.h"
/* One session per process. Returns 1 only after durable RUN_BEGIN. */
int lift_session_start(const char *partial_path, const char *build_id, uint64_t random_a, uint64_t random_b);
/* Preopen the dedicated telemetry destination once, before sampler/guest start. */
int lift_session_attach_path(const char *path);
/* Early marks and errors share the session's sole partial descriptor. */
int lift_session_partial_mark(const char *path,const char *tag);
int lift_session_partial_errno(void);
int lift_session_attach_fatal(const char *path);
int lift_session_append_fatal(const char *data,unsigned long size);
int lift_session_fatal_errno(void);
/* An optional already-open diagnostic log receives the same identity; -1 disables it. */
void lift_session_attach_log(int fd);
const char *lift_session_build(void);
const char *lift_session_run(void);
/* Callback returns a byte count, or a negative value on failure. It must copy
 * snapshots before returning and must not retain locks on return. */
#define LIFT_PROFILE_BUSY (-2)
int lift_telemetry_errno(void);
typedef int (*lift_profile_source)(char *out, size_t capacity, void *context);
void lift_profile_register(lift_profile_source source, void *context);
int lift_profile_sample(uint64_t tick, int final);
void lift_session_end(void);
int lift_profile_write_failed(void);
int lift_session_append_profile(const char *data, unsigned long size, int final);
int lift_session_append_audio(const char *data, unsigned long size, int final);
#endif
