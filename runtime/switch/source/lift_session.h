/* SPDX-License-Identifier: GPL-2.0-or-later */
#ifndef LIFT_SESSION_H
#define LIFT_SESSION_H
#include <stdint.h>
/* One session per process. Returns 1 only after durable RUN_BEGIN. */
int lift_session_start(const char *partial_path, const char *build_id, uint64_t random_a, uint64_t random_b);
/* Add an existing append-only log destination, independently of diagnostic mode. */
int lift_session_attach_path(const char *path);
/* An optional already-open diagnostic log receives the same identity; -1 disables it. */
void lift_session_attach_log(int fd);
const char *lift_session_build(void);
const char *lift_session_run(void);
int lift_session_append_audio(const char *data, unsigned long size, int final);
#endif
