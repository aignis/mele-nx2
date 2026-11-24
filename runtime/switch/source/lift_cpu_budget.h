/* SPDX-License-Identifier: GPL-3.0-or-later */
#pragma once
#include <stdint.h>
#include <stddef.h>
#define LIFT_CPU_BUDGET_SLOTS 49
#ifndef LIFT_CPU_BUDGET_PERIOD
#define LIFT_CPU_BUDGET_PERIOD 4096u
#endif
#ifndef LIFT_CPU_BUDGET_WINDOW
#define LIFT_CPU_BUDGET_WINDOW 64u
#endif
#define LIFT_CPU_BUDGET_FIELDS(X) \
 X(lifetime) X(calls) X(outer_calls) X(sampled_calls) X(windows) X(partial_windows) \
 X(guest_ns) X(hle_ns) X(suspended_ns) X(sample_wall_ns) X(hle_inclusive_ns) \
 X(wait_hint_inclusive_ns) X(clock_reads) X(clock_errors) X(active) X(at_ns) X(phase)
typedef struct {
#define BUDGET_FIELD(n) uint64_t n;
 LIFT_CPU_BUDGET_FIELDS(BUDGET_FIELD)
#undef BUDGET_FIELD
} LiftCpuBudgetSnapshot;
typedef struct { int slot; uint64_t lifetime; } LiftCpuBudgetFrame;
#ifdef __cplusplus
extern "C" {
#endif
#ifdef LIFT_CPU_BUDGET
void lift_cpu_budget_enter(int slot,LiftCpuBudgetFrame *frame);
void lift_cpu_budget_leave(const LiftCpuBudgetFrame *frame);
void lift_cpu_budget_switch(int from,int to);
void lift_cpu_budget_reset(int slot);
void lift_cpu_budget_wait_hint(int slot);
/* Single cooperative runtime OS writer. No retries; returns0 for busy/unknown,
 *1 for a copied slot. Snapshot contains closed intervals, never a live estimate. */
int lift_cpu_budget_read(int slot,LiftCpuBudgetSnapshot *out);
/* One bounded line, no IO. Returns required length; caller detects truncation.
 * Max49 slot rows per pass. Sink owns session identity, timestamp and cadence. */
int lift_cpu_budget_format(int slot,const LiftCpuBudgetSnapshot *value,char *out,size_t capacity);
#endif
#ifdef __cplusplus
}
#endif
