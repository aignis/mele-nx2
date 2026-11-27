// SPDX-License-Identifier: MIT
#pragma once
#include <stddef.h>
#include <stdint.h>
typedef struct { unsigned hud, apm, fps; } LiftOverlayConfig;
typedef struct { uint64_t chord_start, previous, next_frame, io_last; unsigned chord_armed, open, selected, marker, count, cursor; uint64_t frame_ns[120]; LiftOverlayConfig config; } LiftOverlay;
enum { OVERLAY_ZL=1u<<0, OVERLAY_ZR=1u<<1, OVERLAY_MINUS=1u<<2, OVERLAY_UP=1u<<3, OVERLAY_DOWN=1u<<4, OVERLAY_LEFT=1u<<5, OVERLAY_RIGHT=1u<<6, OVERLAY_A=1u<<7, OVERLAY_B=1u<<8 };
void lift_overlay_init(LiftOverlay *s);
uint32_t lift_overlay_input(LiftOverlay *s,uint32_t buttons,uint64_t now_ns);
void lift_overlay_frame(LiftOverlay *s,uint64_t duration_ns);
uint64_t lift_overlay_low_ns(const LiftOverlay *s);
uint64_t lift_overlay_pace(LiftOverlay *s,uint64_t now_ns);
int lift_overlay_auto_boost(const LiftOverlay *s,uint64_t now_ns);
int lift_overlay_parse(LiftOverlayConfig *cfg,const char *text);
int lift_overlay_format(const LiftOverlayConfig *cfg,char *dst,size_t n);
