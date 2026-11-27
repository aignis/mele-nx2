// SPDX-License-Identifier: GPL-2.0-or-later
#pragma once
#include <cstdint>
#include "t272_stage_diag.h"
extern "C" {
void t33_submit(uint64_t,unsigned);
void t33_fatal(const char*,int32_t);
void t537_work(int);
void t537_allocate(uint64_t,uint32_t,int32_t,uint64_t);
int t537_bink_active(void);
const char* t590_diag_build(void);
const char* t590_diag_run(void);
uint64_t t590_clock_tick(void);
uint64_t t590_clock_frequency(void);
}
