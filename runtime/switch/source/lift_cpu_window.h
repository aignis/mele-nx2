/* SPDX-License-Identifier: MIT */
#ifndef LIFT_CPU_WINDOW_H
#define LIFT_CPU_WINDOW_H
#include <stdint.h>
#include <stddef.h>
#include <stdio.h>
typedef struct { uint64_t main_ns, guest_ns; unsigned valid,guest_complete; } LiftCpuWindowCpu;
typedef struct { uint64_t tick, frames, hits, slow, lookups; uint32_t hle; unsigned valid; } LiftCpuWindowPoint;
typedef struct { LiftCpuWindowPoint prev; unsigned seeded; } LiftCpuWindow;
/* Single sampler owner; counters are cumulative. First/reset samples never invent rates.
 * C lookups include direct thread/HLE entries and are not the dispatch slow count. */
static inline int lift_cpu_window_format(LiftCpuWindow *state,char *buf,size_t cap,
                                         LiftCpuWindowPoint now,LiftCpuWindowCpu cpu) {
 LiftCpuWindowPoint old=state->prev;unsigned ready=state->seeded;
 state->prev=now;state->seeded=1;
 unsigned valid=ready && now.valid && old.valid && now.tick>old.tick &&
  now.frames>=old.frames && now.hits>=old.hits && now.slow>=old.slow && now.lookups>=old.lookups;
 uint64_t span=valid?now.tick-old.tick:0,frames=valid?now.frames-old.frames:0;
 uint64_t hits=valid?now.hits-old.hits:0,slow=valid?now.slow-old.slow:0,lookups=valid?now.lookups-old.lookups:0;
 uint32_t hle=valid?(uint32_t)(now.hle-old.hle):0;
 int n=snprintf(buf,cap,"cpu5_frame_source=guest_flip cpu5_valid=%u cpu5_span_ms=%llu cpu5_frames=%llu cpu5_hits=%llu cpu5_slow=%llu cpu5_lookup=%llu cpu5_hle=%u cpu5_cpu_valid=%u cpu5_main_ns=%llu cpu5_guest_ns=%llu cpu5_guest_complete=%u cpu5_main_per_frame_valid=%u cpu5_main_us_per_frame=%.3f cpu5_per_frame_valid=%u cpu5_guest_us_per_frame=%.3f",valid,(unsigned long long)span,(unsigned long long)frames,(unsigned long long)hits,(unsigned long long)slow,(unsigned long long)lookups,hle,cpu.valid,(unsigned long long)cpu.main_ns,(unsigned long long)cpu.guest_ns,cpu.guest_complete,valid&&cpu.valid&&frames!=0,valid&&cpu.valid&&frames?(double)cpu.main_ns/1000.0/(double)frames:0.0,valid&&cpu.valid&&cpu.guest_complete&&frames!=0,valid&&cpu.valid&&cpu.guest_complete&&frames?(double)cpu.guest_ns/1000.0/(double)frames:0.0);
 return n>0&&(size_t)n<cap?n:0;
}
int lift_threads_cpu_window(LiftCpuWindowCpu *out);
#endif
