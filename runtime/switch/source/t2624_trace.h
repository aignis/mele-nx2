/* SPDX-License-Identifier: MIT. Private isolated recorder, no runtime layout flags. */
#ifndef T2624_TRACE_H
#define T2624_TRACE_H
#include "lift_flip_probe.h"
#include <stddef.h>
#ifndef T2624_TRACE
#define T2624_TRACE LIFT_FLIP_DIAGNOSTIC
#endif
#if T2624_TRACE != LIFT_FLIP_DIAGNOSTIC
#error private capture and probe modes must agree
#endif
#if T2624_TRACE && LIFT_RUNTIME_TRACE
#error isolated flip tracing requires LIFT_RUNTIME_TRACE=0
#endif
#ifdef __cplusplus
extern "C" {
#endif
typedef struct {uint64_t serial,ns,tid,kind,ticket,frame,object,value;} T2624Event;
uint64_t t2624_trace_clock(void);
uint64_t t2624_trace_status(uint64_t*,uint64_t);
int t2624_trace_arm(void);
void t2624_trace_stop(void);
int t2624_trace_read(uint64_t,T2624Event*);
uint64_t t2624_trace_frames(void);
int t2624_trace_complete(void);
uint64_t t2624_trace_unmapped(void);
#ifdef __cplusplus
}
#endif
#endif
