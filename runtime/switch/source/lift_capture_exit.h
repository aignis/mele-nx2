/* SPDX-License-Identifier: MIT */
#ifndef LIFT_CAPTURE_EXIT_H
#define LIFT_CAPTURE_EXIT_H
#include <stdio.h>
#include <stdint.h>
#ifdef __cplusplus
extern "C" {
#endif
/* E3 begins once at admitted joint capture, with exact required stream count.
 * Do not enable until HUD actually calls presented after drawing final result. */
int lift_capture_exit_begin(unsigned expected_streams);
FILE *lift_capture_io_open(const char *,const char *);
int lift_capture_io_close(FILE *);
void lift_capture_io_report(const char *stage,int cause);
int lift_capture_fd_close(int fd,const char *stage);
int lift_capture_io_close_untracked(FILE *);
int lift_capture_exit_error(void);
const char *lift_capture_exit_error_stage(void);
int lift_capture_exit_closed(void);
const char *lift_capture_exit_text(void);
void lift_capture_exit_presented(uint64_t now_ms);
int lift_capture_exit_poll(uint64_t now_ms);
#ifdef __cplusplus
}
#endif
#endif
