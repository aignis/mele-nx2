// SPDX-License-Identifier: GPL-3.0-or-later
#pragma once
#include <cstdint>
#include <cstdio>

// Consumer contract for T672. Producer owns synchronization and returns a cached,
// coherent snapshot without GPU waits, file IO, reset-on-read or query submission.
// Zero return / missing symbol means unavailable. Caller initializes size/version;
// producer must reject unsupported ABI. All counters cover the SAME completed
// window, with frames > 0; ns totals divide by frames, never by wall duration.
// CPU consumed may exceed wall time with multiple threads. Stages overlap: do not sum.
// Producer clears validity for stale/incomplete data. No fallback from requested
// configuration, swapchain dimensions, utilization percentages or Finish waits.
struct T8HudMeasurements {
    uint32_t size = sizeof(T8HudMeasurements), version = 1;
    uint64_t frames = 0;
    uint64_t guest_cpu_ns = 0, guest_elapsed_ns = 0;
    uint64_t cp_cpu_ns = 0, cp_elapsed_ns = 0, gpu_elapsed_ns = 0;
    uint32_t valid = 0;
    uint32_t scene_width = 0, scene_height = 0;
    uint32_t scene_origin = 0; // 1=scene viewport, 2=scene scissor; effective area, not allocation
    uint64_t sample_age_ms = 0, draw_ordinal = 0, gpu_submits = 0;
    uint32_t config_status = 0; // 0 unknown, 1 applied, 2 error
    uint32_t requested_height = 0; // explicit request only; 0=unknown/original/dynamic
};
enum : uint32_t {
    T8HudGuestCpu=1, T8HudGuestElapsed=2, T8HudCpCpu=4,
    T8HudCpElapsed=8, T8HudGpuElapsed=16, T8HudScene=32,
    T8HudRequested=64
};
extern "C" int t8_hud_measurements_snapshot(T8HudMeasurements*) __attribute__((weak));
namespace T8::HudMeasurements {
inline T8HudMeasurements Read() {
    T8HudMeasurements s;
    if (!t8_hud_measurements_snapshot || !t8_hud_measurements_snapshot(&s) ||
        s.size != sizeof(s) || s.version != 1) return {};
    return s;
}
inline void Time(char* dst, size_t n, const T8HudMeasurements& s, uint32_t flag, uint64_t ns) {
    if ((s.valid & flag) && s.frames)
        std::snprintf(dst,n,"%.2f",double(ns)/double(s.frames)/1e6);
    else std::snprintf(dst,n,"sin medida");
}
inline void Format(char* dst, size_t n, const T8HudMeasurements& s, uint32_t out_w, uint32_t out_h) {
    char gc[32],ge[32],cc[32],ce[32],gpu[32],scene[112],req[32];
    const bool classified = s.scene_origin==1 || s.scene_origin==2;
    const bool old = s.sample_age_ms>5000; // Collector observation window, not the current frame.
    Time(gc,sizeof gc,s,T8HudGuestCpu,s.guest_cpu_ns);
    Time(ge,sizeof ge,s,T8HudGuestElapsed,s.guest_elapsed_ns);
    Time(cc,sizeof cc,s,T8HudCpCpu,s.cp_cpu_ns);
    Time(ce,sizeof ce,s,T8HudCpElapsed,s.cp_elapsed_ns);
    Time(gpu,sizeof gpu,s,T8HudGpuElapsed,s.gpu_elapsed_ns);
    if ((s.valid&T8HudScene) && s.scene_width && s.scene_height &&
        (s.scene_origin>=1 && s.scene_origin<=3))
        std::snprintf(scene,sizeof scene,"%ux%u (%s%s)",s.scene_width,s.scene_height,s.scene_origin==1?"scene viewport":s.scene_origin==2?"scene scissor":"pase sin clasificar",old?"; muestra antigua":"");
    else std::snprintf(scene,sizeof scene,"%s",old && s.scene_width?"muestra antigua; sin medida actual":"sin medida");
    if(s.gpu_submits && (s.valid&T8HudGpuElapsed)) std::snprintf(gpu,sizeof gpu,"%.2f",double(s.gpu_elapsed_ns)/double(s.gpu_submits)/1e6);
    if ((s.valid&T8HudRequested) && s.requested_height)
        std::snprintf(req,sizeof req,"%up",s.requested_height);
    else std::snprintf(req,sizeof req,"sin dato");
    std::snprintf(dst,n,"%s %s\nSOLICITADA %s | SALIDA %ux%u\nGUEST principal CPU %s ms ultimo frame\nGUEST transcurrida %s ms ultimo frame\nCP CPU consumida %s ms ultimo frame\nCP transcurrida %s ms ultimo frame\nGPU transcurrida %s ms/submit\nCONFIG %s | pase draw %llu edad %llu ms",classified?"ESCENA":"PASE (escena sin identificar)",scene,req,out_w,out_h,gc,ge,cc,ce,gpu,s.config_status==1?"archivo transformado":s.config_status==2?"error":"sin verificar",(unsigned long long)s.draw_ordinal,(unsigned long long)s.sample_age_ms);
}
}
