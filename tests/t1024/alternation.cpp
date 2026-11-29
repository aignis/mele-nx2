// SPDX-License-Identifier: MIT
#include "lift_overlay.h"
#include "t8_frame_profile.h"
#include "t633_resolution_measure.h"
#include <cassert>
#include <thread>
#include <cstdio>
extern "C" void t8_diag_reset() {}
int main(){
 LiftOverlay ui;lift_overlay_init(&ui);assert(ui.config.instrumentation==0);
 LiftOverlayConfig c;assert(lift_overlay_parse(&c,"hud=2\napm=0\nfps=60\n"));assert(c.instrumentation==0);
 assert(lift_overlay_parse(&c,"hud=1\napm=0\nfps=40\nrefresh_ms=500\nresolution=1\n"));assert(!c.instrumentation);
 c.instrumentation=1;char text[160];lift_overlay_format(&c,text,sizeof text);LiftOverlayConfig back;assert(lift_overlay_parse(&back,text));assert(back.instrumentation==1);
 assert(!lift_overlay_parse(&back,"hud=1\napm=0\nfps=60\ninstrumentation=2\n"));
 ui.open=ui.submenu=1;ui.selected=11;lift_overlay_input(&ui,OVERLAY_RIGHT,1);assert(ui.config.instrumentation==1 && ui.config.hud==1);
 auto initial=lift_instrumentation_token();lift_instrumentation_set(0);assert(initial==lift_instrumentation_token());
 std::atomic<uint64_t> sum{};
 {T8::Profile::Scope s{sum};lift_instrumentation_set(1);}assert(sum==0);
 {T8::Profile::Scope s{sum};lift_instrumentation_set(0);}assert(sum==0);
 {T8::Profile::CpScope s{sum};lift_instrumentation_set(1);lift_instrumentation_set(0);}assert(sum==0);
 {T8::Profile::Scope s{sum};std::this_thread::yield();}assert(sum>0);
 T8::Profile::snapshots.Error("test","retained");LiftVcProfile f{};f.frames=1;f.F_ns=123;T8::Profile::snapshots.Publish(f);
 LiftVcProfile out{};assert(T8::Profile::snapshots.Read(out));
 assert(T633::Begin());T633::collector.pending.views=1;T633::Commit();assert(T633::collector.count==1);
 lift_instrumentation_set(1);assert(!T633::Begin());assert(!T633::collector.count);assert(!T8::Profile::snapshots.Read(out));assert(!out.frames);
 for(unsigned i=0;i<10000;++i){assert(!T633::Begin());T8::Profile::Scope s{sum};}auto before=sum.load();
 lift_overlay_frame(&ui,16666667);assert(ui.interval_frames==1 && !ui.count);
 lift_instrumentation_set(0);assert(!T8::Profile::snapshots.Read(out));T8::Profile::snapshots.Publish(f,initial);assert(!T8::Profile::snapshots.Read(out));T8::Profile::snapshots.Publish(f);assert(T8::Profile::snapshots.Read(out)&&out.frames==1);
 LiftVcProfileError error{};assert(T8::Profile::snapshots.ReadError(error)&&error.count==1);
 for(unsigned i=0;i<10000;++i){auto token=lift_instrumentation_token();{T8::Profile::Scope s{sum};lift_instrumentation_set(1);lift_instrumentation_set(0);}assert(!lift_instrumentation_current(token));}assert(sum==before);
 puts("PASS config legacy/new, independent row, idempotence, 10000 alternating scopes, generation snapshots, bounded collector, FPS light, retained errors");
}
