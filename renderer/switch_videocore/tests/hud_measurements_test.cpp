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
extern "C" void lift_overlay_get_hud_lines(char* s,size_t n) { std::snprintf(s,n,"FPS 30.0 33.3ms 1%%LOW 30.0 SHADERS(0)\nMODE -- APM -- -- -- rc=00000000\nCPU 0 GPU 0 EMC 0 MHZ RC 00000000"); }
extern "C" int t8_diag_get_breakdown(T8DiagBreakdown* b) { *b={}; return 1; }
int main() {
    char b[640];
    sample.valid=T8HudRequested; sample.requested_height=720;
    T8::HudMeasurements::Format(b,sizeof b,sample,1920,1080);
    assert(std::strstr(b,"PASE (escena sin identificar) sin medida"));
    assert(std::strstr(b,"SOLICITADA 720p | SALIDA 1920x1080"));
    sample.valid=127; sample.frames=10; sample.guest_cpu_ns=200000000;
    sample.guest_elapsed_ns=100000000; sample.cp_cpu_ns=5000000;
    sample.scene_width=960; sample.scene_height=540; sample.scene_origin=1;
    T8::HudMeasurements::Format(b,sizeof b,sample,1920,1080);
    assert(std::strstr(b,"principal CPU 20.00 ms ultimo frame"));
    assert(std::strstr(b,"GUEST transcurrida 10.00 ms ultimo frame"));
    assert(std::strstr(b,"CP CPU consumida 0.50 ms ultimo frame"));
    assert(std::strstr(b,"960x540 (scene viewport)"));
    assert(std::strstr(b,"CP transcurrida 0.00 ms ultimo frame"));
    assert(std::strstr(b,"GPU transcurrida 0.00 ms/submit"));
    assert(std::strstr(b,"CONFIG sin verificar | pase draw 0 edad 0 ms"));
    sample={}; T8::HudMeasurements::Format(b,sizeof b,sample,1920,1080);
    for(auto line:{"PASE (escena sin identificar) sin medida","SOLICITADA sin dato | SALIDA 1920x1080","GUEST principal CPU sin medida","GUEST transcurrida sin medida","CP CPU consumida sin medida","CP transcurrida sin medida","GPU transcurrida sin medida","CONFIG sin verificar"})assert(std::strstr(b,line));
    sample.frames=0; sample.scene_origin=99;
    T8::HudMeasurements::Format(b,sizeof b,sample,1920,1080);
    assert(!std::strstr(b,"20.00")); assert(std::strstr(b,"PASE (escena sin identificar) sin medida"));
    T8::FpsHud::State state;
    std::vector<uint8_t> pixels(T8::FpsHud::kStagingBytes);
    auto update=[&](uint64_t ns) { state.UpdateAndRasterize(ns,{1920,1080},VK_FORMAT_R8G8B8A8_UNORM,pixels.data()); };
    update(1); assert(reads==1);
    update(100000001); assert(reads==1 && !state.rasterized);
    ++revision; update(200000001); assert(reads==1);
    update(500000001); assert(reads==2);
    assert(std::strstr(state.text,"FPS 30.0"));
    for(auto line:{"MODE --","CPU 0 GPU 0 EMC 0","clk_gpu_mhz --","PASE (escena sin identificar) sin medida","SOLICITADA sin dato","GUEST principal CPU sin medida","GUEST transcurrida sin medida","CP CPU consumida sin medida","CP transcurrida sin medida","GPU transcurrida sin medida","CONFIG sin verificar"})assert(std::strstr(state.text,line));
    assert(std::count(state.text,state.text+std::strlen(state.text),'\n')<T8::FpsHud::kMaxLines);
    sample.version=99; update(1000000001); assert(reads==3);
    assert(state.measurements.valid==0);
    std::puts("PASS HUD units, absence, origin, ABI, cadence, FPS");
}
