#include "t8_diag_switches.h"
#include "t8_frame_profile.h"
#include <cassert>
extern "C" int t8_diag_monitor_breakdown(T8DiagBreakdown*);
int main(){T8DiagBreakdown b{}; LiftVcProfile p{};p.frames=10;p.F_ns=1000000000;p.R_cp_ns=100000000;T8::Profile::snapshots.Publish(p);t8_diag_monitor_breakdown(&b);assert(b.cp_ms==10 && b.game_ms==90);p.frames=2;p.F_ns=100000000;p.R_cp_ns=40000000;T8::Profile::snapshots.Publish(p);t8_diag_monitor_breakdown(&b);assert(b.cp_ms==20 && b.game_ms==30);t8_diag_get_breakdown(&b);assert(b.cp_ms>11 && b.cp_ms<12);}
