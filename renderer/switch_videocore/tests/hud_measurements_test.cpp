// SPDX-License-Identifier: GPL-3.0-or-later
#define VK_NO_PROTOTYPES
#include "t8_fps_hud.h"
#include <cassert>
#include <string>
#include <vector>
static unsigned reads=0, revision=0;
static T8HudMeasurements sample;
extern "C" int t8_hud_measurements_snapshot(T8HudMeasurements* s) { ++reads; *s=sample; return 1; }
extern "C" unsigned lift_overlay_revision() { return revision; }
extern "C" unsigned lift_overlay_refresh_ms() { return 500; }
extern "C" void lift_overlay_get_hud_lines(char* s,size_t n) { std::snprintf(s,n,"FPS 30.0"); }
extern "C" int t8_diag_get_breakdown(T8DiagBreakdown* b) { *b={}; return 1; }
int main() {
    char b[640];
    sample.valid=T8HudRequested; sample.requested_height=720;
    T8::HudMeasurements::Format(b,sizeof b,sample,1920,1080);
    assert(std::strstr(b,"INTERNA sin medida"));
    assert(std::strstr(b,"SOLICITADA 720p | SALIDA 1920x1080"));
    sample.valid=127; sample.frames=10; sample.guest_cpu_ns=200000000;
    sample.guest_elapsed_ns=100000000; sample.cp_cpu_ns=5000000;
    sample.scene_width=960; sample.scene_height=540; sample.scene_origin=1;
    T8::HudMeasurements::Format(b,sizeof b,sample,1920,1080);
    assert(std::strstr(b,"CPU consumida 20.00 ms/frame"));
    assert(std::strstr(b,"GUEST transcurrida 10.00 ms/frame"));
    assert(std::strstr(b,"CP CPU consumida 0.50 ms/frame"));
    assert(std::strstr(b,"960x540 (scene viewport)"));
    sample.frames=0; sample.scene_origin=99;
    T8::HudMeasurements::Format(b,sizeof b,sample,1920,1080);
    assert(!std::strstr(b,"20.00")); assert(std::strstr(b,"INTERNA sin medida"));
    T8::FpsHud::State state;
    std::vector<uint8_t> pixels(T8::FpsHud::kStagingBytes);
    auto update=[&](uint64_t ns) { state.UpdateAndRasterize(ns,{1920,1080},VK_FORMAT_R8G8B8A8_UNORM,pixels.data()); };
    update(1); assert(reads==1);
    update(100000001); assert(reads==1 && !state.rasterized);
    ++revision; update(200000001); assert(reads==1);
    update(500000001); assert(reads==2);
    assert(std::strstr(state.text,"FPS 30.0"));
    sample.version=99; update(1000000001); assert(reads==3);
    assert(state.measurements.valid==0);
    std::puts("PASS HUD units, absence, origin, ABI, cadence, FPS");
}
