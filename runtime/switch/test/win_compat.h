/* Lets the portable host tests build with clang on Windows (no clock_gettime in the UCRT). */
#if defined(_WIN32)
#include <time.h>
#ifndef CLOCK_MONOTONIC
#define CLOCK_MONOTONIC 1
static inline int clock_gettime(int clk, struct timespec *ts) { (void)clk; return timespec_get(ts, TIME_UTC) ? 0 : -1; }
#endif
#endif
