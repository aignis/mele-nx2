#pragma once
#include <stdint.h>
#include <stddef.h>
extern uint8_t *t51_guest;
extern unsigned t51_read_calls,t51_seek_calls;
extern uint64_t t51_last_request,t51_read_cap;
extern int t51_fail_seek,t51_fail_read,t51_fail_alloc;
extern uint64_t t51_patch_logs;
void t51_reset_io(void);
uint64_t t51_backend_position(void);
size_t t51_live_allocations(void);
size_t t51_peak_allocations(void);
uint64_t t51_call(const char*,uint64_t,uint64_t,uint64_t,uint64_t,uint64_t);
int t51_try_fios_lock(void);
