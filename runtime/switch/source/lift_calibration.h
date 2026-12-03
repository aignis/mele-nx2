/* SPDX-License-Identifier: MIT */
#ifndef LIFT_CALIBRATION_H
#define LIFT_CALIBRATION_H
#include <stdint.h>
#include <stddef.h>
#include <stdatomic.h>
#define LIFT_CAL_EVENTS 128
#define LIFT_CAL_READS 16384
#define LIFT_CAL_BYTES 262144
/* Fixed bounded schema is checked against image anchors and live metaclasses.
 * Reflected gameplay property offsets are NEVER fixed constants. */
typedef int (*LiftCalRead)(void *,uint64_t,void *,size_t);
typedef struct { uint64_t image_size,arena_size,world_slot,engine_slot,names; unsigned char image_sha[32]; } LiftCalLayout;
typedef struct { uint64_t us;uint32_t buttons;uint8_t axes[6],connected; } LiftCalEvent;
typedef struct { atomic_flag busy;atomic_uint enabled,count,dropped;atomic_uint_fast64_t key;atomic_uint tail;LiftCalEvent events[LIFT_CAL_EVENTS]; } LiftCalCapture;
typedef struct { unsigned valid,reads,bytes;char reason[64],world_name[96],world_type[96],engine_type[96];uint64_t world,engine; } LiftCalWitness;
void lift_cal_start(LiftCalCapture *,int);
void lift_cal_note(LiftCalCapture *,const LiftCalEvent *);
int lift_cal_copy(LiftCalCapture *,LiftCalEvent *,unsigned *,unsigned *);
LiftCalWitness lift_cal_witness(LiftCalRead,void *,const LiftCalLayout *);
void lift_calibration_init(void);
/* Hook after final serialization; clock_is_monotonic must be g_time_us==NULL.
 * Init MUST precede guest thread start. Calls before init invalidate capture. */
void lift_calibration_delivered(const void *,int clock_is_monotonic);
void lift_calibration_marker(unsigned,uint64_t);
#endif
