// SPDX-License-Identifier: GPL-3.0-or-later
// Lightweight top-left FPS and frame-time (ms) HUD overlay for Switch 2 presentation.
// Zero extra Vulkan pipelines: renders a compact 5x7 bitmap font into a small host-visible
// staging buffer every second and copies it onto the swapchain image via vkCmdCopyBufferToImage.

#pragma once

#include <algorithm>
#include <array>
#include <chrono>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <vulkan/vulkan.h>

#include "lift_hud_geometry.h"
#include "t8_diag_switches.h"
#include "t8_hud_measurements.h"
extern "C" {
void lift_overlay_get_hud_lines(char*, size_t) __attribute__((weak));
// Producer owns menu scroll; reserved is the wrapped rows appended by renderer.
void lift_overlay_set_hud_budget(unsigned columns,unsigned rows,unsigned reserved) __attribute__((weak));
unsigned lift_overlay_hud_mode(void) __attribute__((weak));
unsigned lift_overlay_revision(void) __attribute__((weak));
unsigned lift_overlay_is_open(void) __attribute__((weak));
uint64_t lift_overlay_clk_gpu_mhz(void) __attribute__((weak));
}
// T377: CPU = current presentation core busy time from Horizon idle ticks;
// fallback = renderer active frame time. GPUw = scheduler finish/wait wall time.
// Percentages are clamped to one core / one wall interval. VMA = committed MiB,
// obtained at 1 Hz via existing weak t33_cached_vma ("--" if unlinked).
// That diagnostic getter computes allocator CPU statistics; it performs no GPU
// queries/readbacks. No extra synchronization or allocation is added per frame.
// E2: rebuild abi/backend.cpp; t33_cached_vma is already supplied by t196_buffer_diag.
namespace T8::FpsHud {

static constexpr uint32_t kMaxChars = 68;     // compact monitor line
static constexpr uint32_t kMaxLines = LIFT_HUD_MAX_H / LIFT_HUD_LINE_PITCH;
static constexpr uint32_t kGlyphW = 5;
static constexpr uint32_t kGlyphH = 7;
static constexpr uint32_t kGlyphAdvance = 6;  // 5px glyph + 1px spacing
static constexpr uint32_t kScaleDefault = 3;  // 15x21 px glyphs: crisp at 1080p and 720p
static constexpr uint32_t kPadX = 8;
static constexpr uint32_t kPadY = 6;
static constexpr uint32_t kMarginX = 16;
static constexpr uint32_t kMarginY = 16;
static constexpr uint32_t kMaxHudW = 1024; // maximum width
static constexpr uint32_t kMaxHudH = 2160;                   // 33 px
static constexpr size_t kStagingBytes = static_cast<size_t>(kMaxHudW) * kMaxHudH * 4u;      // fixed allocation at HUD creation
static constexpr uint64_t kUpdatePeriodNs = 1'000'000'000ull;                                 // 1 Hz

struct HudRect {
    uint32_t x = 0;
    uint32_t y = 0;
    uint32_t w = 0;
    uint32_t h = 0;
    uint32_t scale = kScaleDefault;
    bool valid = false;
};

inline bool IsEnabledByEnv() {
    const char* env = std::getenv("ME1_FPS_HUD");
    if (!env || !*env) {
#ifdef __SWITCH__
        return true;  // Active by default on Switch 2
#else
        return false; // Opt-in on PC unless explicitly enabled
#endif
    }
    return !(std::strcmp(env, "0") == 0 || std::strcmp(env, "false") == 0 ||
             std::strcmp(env, "off") == 0 || std::strcmp(env, "OFF") == 0);
}

inline bool FormatSupportsCopy(VkFormat fmt, bool& is_bgra) {
    switch (fmt) {
    case VK_FORMAT_R8G8B8A8_UNORM:
    case VK_FORMAT_R8G8B8A8_SRGB:
        is_bgra = false;
        return true;
    case VK_FORMAT_B8G8R8A8_UNORM:
    case VK_FORMAT_B8G8R8A8_SRGB:
        is_bgra = true;
        return true;
    default:
        return false;
    }
}

// 5x7 bitmap font (MSB bit 4 = left column, bit 0 = right column).
inline const uint8_t* GlyphRows(char ch) {
    static constexpr uint8_t arrows[4][7]={{4,14,21,4,4,4,4},{4,4,4,4,21,14,4},{4,8,31,8,4,0,0},{4,2,31,2,4,0,0}};
    if(ch>=1&&ch<=4)return arrows[ch-1];
    static constexpr uint8_t letters[26][7] = {
{14,17,17,31,17,17,17},{30,17,17,30,17,17,30},{14,17,16,16,16,17,14},{30,17,17,17,17,17,30},{31,16,16,30,16,16,31},{31,16,16,30,16,16,16},{14,17,16,23,17,17,15},{17,17,17,31,17,17,17},{14,4,4,4,4,4,14},{7,2,2,2,18,18,12},{17,18,20,24,20,18,17},{16,16,16,16,16,16,31},{17,27,21,21,17,17,17},{17,25,21,19,17,17,17},{14,17,17,17,17,17,14},{30,17,17,30,16,16,16},{14,17,17,17,21,18,13},{30,17,17,30,20,18,17},{15,16,16,14,1,1,30},{31,4,4,4,4,4,4},{17,17,17,17,17,17,14},{17,17,17,17,17,10,4},{17,17,17,21,21,21,10},{17,17,10,4,10,17,17},{17,17,10,4,4,4,4},{31,1,2,4,8,16,31}};
    if (ch >= 'a' && ch <= 'z') ch -= 'a' - 'A';
    if (ch >= 'A' && ch <= 'Z') return letters[ch - 'A'];
    static constexpr uint8_t left[7]={2,4,8,8,8,4,2}, right[7]={8,4,2,2,2,4,8}, slash[7]={1,2,2,4,8,8,16}, greater[7]={16,8,4,2,4,8,16};
    if(ch=='(') return left;
    if(ch==')') return right;
    if(ch=='/') return slash;
    if(ch=='>') return greater;
    static constexpr uint8_t kSpace[7] = {0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00};
    static constexpr uint8_t kDash[7]  = {0x00, 0x00, 0x00, 0x1F, 0x00, 0x00, 0x00};
    static constexpr uint8_t kDot[7]   = {0x00, 0x00, 0x00, 0x00, 0x00, 0x0C, 0x0C};
    static constexpr uint8_t kColon[7] = {0x00, 0x0C, 0x0C, 0x00, 0x0C, 0x0C, 0x00};
    static constexpr uint8_t kDigits[10][7] = {
        {0x0E, 0x11, 0x13, 0x15, 0x19, 0x11, 0x0E}, // 0
        {0x04, 0x0C, 0x04, 0x04, 0x04, 0x04, 0x0E}, // 1
        {0x0E, 0x11, 0x01, 0x02, 0x04, 0x08, 0x1F}, // 2
        {0x1F, 0x02, 0x04, 0x02, 0x01, 0x11, 0x0E}, // 3
        {0x02, 0x06, 0x0A, 0x12, 0x1F, 0x02, 0x02}, // 4
        {0x1F, 0x10, 0x1E, 0x01, 0x01, 0x11, 0x0E}, // 5
        {0x06, 0x08, 0x10, 0x1E, 0x11, 0x11, 0x0E}, // 6
        {0x1F, 0x01, 0x02, 0x04, 0x08, 0x08, 0x08}, // 7
        {0x0E, 0x11, 0x11, 0x0E, 0x11, 0x11, 0x0E}, // 8
        {0x0E, 0x11, 0x11, 0x0F, 0x01, 0x02, 0x0C}, // 9
    };
    static constexpr uint8_t kF[7] = {0x1F, 0x10, 0x10, 0x1E, 0x10, 0x10, 0x10};
    static constexpr uint8_t kP[7] = {0x1E, 0x11, 0x11, 0x1E, 0x10, 0x10, 0x10};
    static constexpr uint8_t kS[7] = {0x0F, 0x10, 0x10, 0x0E, 0x01, 0x01, 0x1E};
    static constexpr uint8_t km[7] = {0x00, 0x00, 0x1A, 0x15, 0x15, 0x11, 0x11};
    static constexpr uint8_t ks[7] = {0x00, 0x00, 0x0F, 0x10, 0x0E, 0x01, 0x1E};

    static constexpr uint8_t x67[7] = {14,17,16,16,16,17,14};
    if (ch == 'C') return x67;
    static constexpr uint8_t x85[7] = {17,17,17,17,17,17,14};
    if (ch == 'U') return x85;
    static constexpr uint8_t x71[7] = {14,17,16,23,17,17,15};
    if (ch == 'G') return x71;
    static constexpr uint8_t x119[7] = {0,0,17,17,21,21,10};
    if (ch == 'w') return x119;
    static constexpr uint8_t x86[7] = {17,17,17,17,17,10,4};
    if (ch == 'V') return x86;
    static constexpr uint8_t x65[7] = {14,17,17,31,17,17,17};
    if (ch == 'A') return x65;
    static constexpr uint8_t x77[7] = {17,27,21,21,17,17,17};
    if (ch == 'M') return x77;
    static constexpr uint8_t x37[7] = {25,25,2,4,8,19,19};
    if (ch == '%') return x37;
    static constexpr uint8_t x124[7] = {4,4,4,4,4,4,4};
    if (ch == '|') return x124;
    if (ch >= '0' && ch <= '9') return kDigits[ch - '0'];
    switch (ch) {
    case 'F': return kF;
    case 'P': return kP;
    case 'S': return kS;
    case 'm': case 'M': return km;
    case 's': return ks;
    case '.': return kDot;
    case ':': return kColon;
    case '-': return kDash;
    default:  return kSpace;
    }
}

inline HudRect ComputeRect(VkExtent2D extent, uint32_t char_count, uint32_t lines = 1) {
    const uint32_t chars = std::min(std::max(char_count, 1u), kMaxChars);
    for (uint32_t scale = kScaleDefault; scale >= 1; --scale) {
        const uint32_t w = chars * kGlyphAdvance * scale + 2 * kPadX;
        const uint32_t h = (lines * (kGlyphH + 2) - 2) * scale + 2 * kPadY;
        const uint32_t mx = (extent.width >= w + kMarginX * 2) ? kMarginX : 0u;
        const uint32_t my = (extent.height >= h + kMarginY * 2) ? kMarginY : 0u;
        if (mx + w <= extent.width && my + h <= extent.height && w <= kMaxHudW && h <= kMaxHudH) {
            return HudRect{mx, my, w, h, scale, true};
        }
    }
    return HudRect{};
}

inline void PackPixel(uint8_t* dst, uint8_t r, uint8_t g, uint8_t b, uint8_t a, bool is_bgra) {
    if (is_bgra) {
        dst[0] = b; dst[1] = g; dst[2] = r; dst[3] = a;
    } else {
        dst[0] = r; dst[1] = g; dst[2] = b; dst[3] = a;
    }
}

inline bool RasterizeBanner(uint8_t* dst, const HudRect& rect, const char* text, bool is_bgra, bool panel = false) {
    if (!dst || !rect.valid || !text) return false;
    const uint32_t footer=panel?7*rect.scale+10:0;
    if (!rect.scale || rect.w<=2*kPadX || rect.h<=2*kPadY+footer) return false;
    const uint32_t columns=std::min(kMaxChars,(rect.w-2*kPadX)/(kGlyphAdvance*rect.scale));
    const uint32_t budget=(rect.h-2*kPadY-footer+2*rect.scale)/((kGlyphH+2)*rect.scale);
    uint32_t needed=1, column=0;
    for(const char* c=text;*c;++c) {
        if(*c=='\n'){++needed;column=0;}else if(++column>columns)return false;
    }
    if(needed>budget)return false; // caller must wrap and scroll using this same budget

    // Fill solid dark background with subtle 1px border for legibility over dark or bright frames.
    for (uint32_t y = 0; y < rect.h; ++y) {
        const bool border_y = (y == 0 || y + 1 == rect.h);
        for (uint32_t x = 0; x < rect.w; ++x) {
            const bool border = border_y || (x == 0 || x + 1 == rect.w);
            uint8_t* p = dst + (static_cast<size_t>(y) * rect.w + x) * 4u;
            if (panel) { if (x+1==rect.w) PackPixel(p,45,51,64,255,is_bgra); else PackPixel(p,22,24,30,255,is_bgra); }
            else if (border) PackPixel(p,72,84,98,255,is_bgra);
            else PackPixel(p,12,14,18,255,is_bgra);
        }
    }

    // Highlight only rows whose first character is the selection marker.
    uint32_t row = 0;
    for (const char* start=text; *start && row<budget; ++row) {
        if (*start=='>') {
            const uint32_t top=kPadY+row*(kGlyphH+2)*rect.scale;
            for(uint32_t y=top;y<std::min(rect.h,top+(kGlyphH+2)*rect.scale);++y)
                for(uint32_t x=1;x+1<rect.w;++x) { if(panel && x<5) PackPixel(dst+(size_t(y)*rect.w+x)*4,59,130,246,255,is_bgra); else if(panel) PackPixel(dst+(size_t(y)*rect.w+x)*4,37,43,55,255,is_bgra); else PackPixel(dst+(size_t(y)*rect.w+x)*4,24,64,130,255,is_bgra); }
        }
        if(panel && row>=2) {const uint32_t y=kPadY+(row+1)*(kGlyphH+2)*rect.scale-1; if(y<rect.h)for(uint32_t x=5;x+1<rect.w;++x)PackPixel(dst+(size_t(y)*rect.w+x)*4,36,41,52,255,is_bgra);}
        const char* next=std::strchr(start,'\n'); if(!next)break; start=next+1;
    }
    const size_t len = std::strlen(text);
    bool selected = text[0]=='>';
    uint32_t col = 0, line = 0;
    for (size_t ci = 0; ci < len && line < budget; ++ci) {
        if (text[ci] == '\n') { ++line; col = 0; selected = text[ci+1]=='>'; continue; }
        if (col >= columns) continue;
        const uint32_t column = col++;
        const uint8_t* rows = GlyphRows(text[ci]);
        const uint32_t base_x = kPadX + column * kGlyphAdvance * rect.scale;
        for (uint32_t gy = 0; gy < kGlyphH; ++gy) {
            const uint8_t bits = rows[gy];
            for (uint32_t gx = 0; gx < kGlyphW; ++gx) {
                if (((bits >> (kGlyphW - 1 - gx)) & 1u) == 0) continue;
                for (uint32_t sy = 0; sy < rect.scale; ++sy) {
                    const uint32_t py = kPadY + (line * (kGlyphH + 2) + gy) * rect.scale + sy;
                    if (py >= rect.h) continue;
                    for (uint32_t sx = 0; sx < rect.scale; ++sx) {
                        const uint32_t px = base_x + gx * rect.scale + sx;
                        if (px >= rect.w) continue;
                        uint8_t* p = dst + (static_cast<size_t>(py) * rect.w + px) * 4u;
                        if(panel) PackPixel(p,245,247,250,255,is_bgra); else PackPixel(p, selected?255:140, 255, selected?40:150, 255, is_bgra);
                    }
                }
            }
        }
    }
    if(panel) {
        const uint32_t yline=rect.h-footer;
        for(uint32_t x=1;x+1<rect.w;++x) PackPixel(dst+(size_t(yline)*rect.w+x)*4,36,41,52,255,is_bgra);
        const char* footer="\1\2 MOVER  \3\4 VALOR  A ACCION  B VOLVER";
        for(uint32_t c=0;footer[c];++c) { const uint8_t* glyph=GlyphRows(footer[c]); for(uint32_t gy=0;gy<7;++gy)for(uint32_t gx=0;gx<5;++gx)if((glyph[gy]>>(4-gx))&1u)for(uint32_t sy=0;sy<rect.scale;++sy)for(uint32_t sx=0;sx<rect.scale;++sx){uint32_t x=8+(c*6+gx)*rect.scale+sx,y=yline+5+gy*rect.scale+sy;if(x<rect.w-1&&y<rect.h)PackPixel(dst+(size_t(y)*rect.w+x)*4,245,247,250,255,is_bgra);}}
    }
    return true;
}

inline int Percent(uint64_t active, uint64_t elapsed) {
    return elapsed ? int(std::min(100.0, 100.0 * double(active) / double(elapsed))) : 0;
}

extern "C" int t8_diag_monitor_breakdown(T8DiagBreakdown*) __attribute__((weak));
extern "C" unsigned lift_overlay_refresh_ms(void) __attribute__((weak));
struct State {
    uint64_t window_start_ns = 0;
    uint32_t frames_in_window = 0;
    double smooth_fps = 0.0;
    double smooth_ms = 0.0;
    bool has_sample = false;
    bool dirty = true;
    VkExtent2D last_extent{0, 0};
    VkFormat last_format = VK_FORMAT_UNDEFINED;
    HudRect cached_rect{};
    unsigned revision = ~0u;
    char text[LIFT_HUD_TEXT_BYTES] = "FPS --.- | CORE --% | GPUwait --% | VMA --M";
    int cpu_percent = -1, gpu_percent = -1;
    uint64_t vma_mib = 0;
    bool vma_valid = false;
    bool rasterized = false;
    T8DiagBreakdown monitor{};
    bool monitor_due = true;
    T8HudMeasurements measurements{};
    bool measurements_due = true;

    static uint64_t NowNs() {
#ifdef __SWITCH__
        return armTicksToNs(armGetSystemTick());
#else
        const auto now = std::chrono::steady_clock::now().time_since_epoch();
        return static_cast<uint64_t>(std::chrono::duration_cast<std::chrono::nanoseconds>(now).count());
#endif
    }

    // Updates smoothed FPS/ms every >= 1 s and rasterizes into `mapped_staging` only when dirty.
    // Returns true if `cached_rect` is valid and ready to copy onto the swapchain image.
    bool UpdateAndRasterize(uint64_t now_ns, VkExtent2D extent, VkFormat format, uint8_t* mapped_staging) {
        rasterized = false;
        bool is_bgra = false;
        if (!mapped_staging || !FormatSupportsCopy(format, is_bgra)) return false;

        if (window_start_ns == 0) {
            window_start_ns = now_ns;
            frames_in_window = 0;
            dirty = true;
        } else {
            ++frames_in_window;
            const uint64_t elapsed_ns = (now_ns > window_start_ns) ? (now_ns - window_start_ns) : 0;
            if (elapsed_ns >= (lift_overlay_refresh_ms ? uint64_t(lift_overlay_refresh_ms())*1000000ull : kUpdatePeriodNs) && frames_in_window > 0) {
                const double inst_fps = static_cast<double>(frames_in_window) * 1e9 / static_cast<double>(elapsed_ns);
                const double inst_ms = static_cast<double>(elapsed_ns) / (static_cast<double>(frames_in_window) * 1e6);
                if (!has_sample) {
                    smooth_fps = inst_fps;
                    smooth_ms = inst_ms;
                    has_sample = true;
                } else {
                    smooth_fps = 0.35 * inst_fps + 0.65 * smooth_fps;
                    smooth_ms = 0.35 * inst_ms + 0.65 * smooth_ms;
                }
                const double clamped_fps = std::clamp(smooth_fps, 0.0, 999.9);
                char cpu[8] = "--", gpu[8] = "--", vma[24] = "--";
                if (cpu_percent >= 0) std::snprintf(cpu, sizeof cpu, "%d", std::clamp(cpu_percent,0,100));
                if (gpu_percent >= 0) std::snprintf(gpu, sizeof gpu, "%d", std::clamp(gpu_percent,0,100));
                if (vma_valid) std::snprintf(vma, sizeof vma, "%llu", (unsigned long long)vma_mib);
                std::snprintf(text, sizeof(text), "FPS %.1f | CORE %s%% | GPUwait %s%% | VMA %sM", clamped_fps, cpu, gpu, vma);
                window_start_ns = now_ns;
                frames_in_window = 0;
                dirty = true; monitor_due = true; measurements_due = true;
            }
        }

        if (extent.width != last_extent.width || extent.height != last_extent.height || format != last_format) {
            last_extent = extent;
            last_format = format;
            dirty = true;
        }

        const unsigned current_revision = lift_overlay_revision ? lift_overlay_revision() : 0;
        if (current_revision != revision) { revision = current_revision; dirty = true; }
        if (dirty) {
            if (char* previous = std::strstr(text, "\nINTERNA ")) *previous = 0;
            if (measurements_due) { measurements = T8::HudMeasurements::Read(); measurements_due = false; }
            if(lift_overlay_get_hud_lines) {
                const bool panel=lift_overlay_is_open && lift_overlay_is_open();
                const auto geometry=lift_hud_geometry(extent.width,extent.height);
                const unsigned columns=panel?geometry.columns:kMaxChars;
                if(monitor_due) {if(t8_diag_monitor_breakdown)t8_diag_monitor_breakdown(&monitor);else t8_diag_get_breakdown(&monitor);monitor_due=false;}
                // Discovery pass identifies renderer additions. Producer must be a
                // formatting getter, and must not apply commands during either pass.
                if(lift_overlay_set_hud_budget)lift_overlay_set_hud_budget(columns,geometry.rows,0);
                lift_overlay_get_hud_lines(text,sizeof text);text[sizeof text-1]=0;
                if(*text && !panel) {
                    char suffix[2048]={}, wrapped_suffix[4096];unsigned reserved=0;
                    bool overflow=false;
                    auto append=[&](const char* value) {
                        const size_t used=std::strlen(suffix);
                        const int n=std::snprintf(suffix+used,sizeof suffix-used,"%s%s",used?"\n":"",value);
                        if(n<0 || size_t(n)>=sizeof suffix-used)overflow=true;
                    };
                    char extra[256];
                    if(!std::strstr(text,"clk_gpu_mhz")) {
                        if(lift_overlay_clk_gpu_mhz)std::snprintf(extra,sizeof extra,"clk_gpu_mhz %llu",(unsigned long long)lift_overlay_clk_gpu_mhz());
                        else std::snprintf(extra,sizeof extra,"clk_gpu_mhz --");append(extra);
                    }
                    if(!std::strstr(text,"rc="))append("APM rc --");
                    if(monitor.shaders_compiling){std::snprintf(extra,sizeof extra,"SHADERS (%llu)",(unsigned long long)monitor.shaders_compiling);append(extra);}
                    char measured[640];T8::HudMeasurements::Format(measured,sizeof measured,measurements,extent.width,extent.height);append(measured);
                    if(!lift_hud_wrap(wrapped_suffix,sizeof wrapped_suffix,suffix,columns,&reserved))overflow=true;
                    if(lift_overlay_set_hud_budget) {
                        lift_overlay_set_hud_budget(columns,geometry.rows,reserved);
                        lift_overlay_get_hud_lines(text,sizeof text);text[sizeof text-1]=0;
                    }
                    const size_t used=std::strlen(text);
                    const int n=std::snprintf(text+used,sizeof text-used,"\n%s",suffix);
                    if(n<0 || size_t(n)>=sizeof text-used)overflow=true;
                    if(overflow)std::snprintf(text,sizeof text,"ERROR HUD suffix buffer");
                }
            }
            const bool panel=lift_overlay_is_open && lift_overlay_is_open();
            const auto geometry=lift_hud_geometry(extent.width,extent.height);
            char wrapped[LIFT_HUD_TEXT_BYTES];unsigned wrapped_rows=0;
            const unsigned columns=panel?geometry.columns:kMaxChars;
            if(*text && !lift_hud_wrap(wrapped,sizeof wrapped,text,columns,&wrapped_rows)) {
                std::snprintf(text,sizeof text,"ERROR HUD buffer or viewport");
            } else if(*text) std::memcpy(text,wrapped,std::strlen(wrapped)+1);
            uint32_t cols=0,max_cols=0,lines=1;
            for(const char* c=text;*c;++c) {if(*c=='\n'){max_cols=std::max(max_cols,cols);cols=0;++lines;}else ++cols;}
            max_cols=std::max(max_cols,cols);
            cached_rect=*text?(panel?HudRect{0,0,geometry.width,geometry.height,geometry.scale,geometry.columns>=3 && geometry.rows>0}:ComputeRect(extent,max_cols,lines)):HudRect{};
            if(cached_rect.valid) {
                if(!RasterizeBanner(mapped_staging,cached_rect,text,is_bgra,panel)) {
                    std::snprintf(text,sizeof text,"ERROR HUD viewport overflow");
                    rasterized=RasterizeBanner(mapped_staging,cached_rect,text,is_bgra,panel);
                } else rasterized=true;
            }
            dirty = false;
        }
        return cached_rect.valid;
    }
};

#ifndef VK_NO_PROTOTYPES
// Records the WAW transfer barrier + vkCmdCopyBufferToImage onto `swapchain_image`
// (which must already be in VK_IMAGE_LAYOUT_TRANSFER_DST_OPTIMAL after the main vkCmdBlitImage).
inline void RecordOverlay(VkCommandBuffer cmd, VkBuffer staging_buf, VkImage swapchain_image,
                          const HudRect& rect, PFN_vkCmdPipelineBarrier2 fn_barrier2 = nullptr) {
    if (!rect.valid || staging_buf == VK_NULL_HANDLE || swapchain_image == VK_NULL_HANDLE) return;

    VkImageMemoryBarrier2 waw{VK_STRUCTURE_TYPE_IMAGE_MEMORY_BARRIER_2};
    waw.srcStageMask = VK_PIPELINE_STAGE_2_TRANSFER_BIT;
    waw.srcAccessMask = VK_ACCESS_2_TRANSFER_WRITE_BIT;
    waw.dstStageMask = VK_PIPELINE_STAGE_2_TRANSFER_BIT;
    waw.dstAccessMask = VK_ACCESS_2_TRANSFER_WRITE_BIT;
    waw.oldLayout = VK_IMAGE_LAYOUT_TRANSFER_DST_OPTIMAL;
    waw.newLayout = VK_IMAGE_LAYOUT_TRANSFER_DST_OPTIMAL;
    waw.srcQueueFamilyIndex = VK_QUEUE_FAMILY_IGNORED;
    waw.dstQueueFamilyIndex = VK_QUEUE_FAMILY_IGNORED;
    waw.image = swapchain_image;
    waw.subresourceRange = {VK_IMAGE_ASPECT_COLOR_BIT, 0, 1, 0, 1};

    VkDependencyInfo dep{VK_STRUCTURE_TYPE_DEPENDENCY_INFO};
    dep.imageMemoryBarrierCount = 1;
    dep.pImageMemoryBarriers = &waw;
    if (fn_barrier2) {
        fn_barrier2(cmd, &dep);
    } else {
        vkCmdPipelineBarrier2(cmd, &dep);
    }

    VkBufferImageCopy region{};
    region.bufferOffset = 0;
    region.bufferRowLength = rect.w;
    region.bufferImageHeight = rect.h;
    region.imageSubresource = {VK_IMAGE_ASPECT_COLOR_BIT, 0, 0, 1};
    region.imageOffset = {static_cast<int32_t>(rect.x), static_cast<int32_t>(rect.y), 0};
    region.imageExtent = {rect.w, rect.h, 1};
    vkCmdCopyBufferToImage(cmd, staging_buf, swapchain_image,
                           VK_IMAGE_LAYOUT_TRANSFER_DST_OPTIMAL, 1, &region);
}
#endif

} // namespace T8::FpsHud
