#include "t8_hud_measurements.h"
#include <cassert>
#include <cstring>
int main(){
 T8HudMeasurements s; char b[2048]; s.valid=T8HudScene; s.scene_width=960;s.scene_height=540;s.scene_origin=3;s.config_status=1;
 T8::HudMeasurements::Format(b,sizeof b,s,1920,1080);
 assert(strstr(b,"PASE (escena sin identificar) 960x540 (pase sin clasificar)"));
 assert(strstr(b,"CONFIG archivo transformado"));assert(!strstr(b,"muestra antigua"));
 s.sample_age_ms=5838;T8::HudMeasurements::Format(b,sizeof b,s,1920,1080);assert(strstr(b,"muestra antigua"));
 s.scene_origin=1;T8::HudMeasurements::Format(b,sizeof b,s,1920,1080);assert(strstr(b,"ESCENA 960x540 (scene viewport; muestra antigua)"));
 s.valid=0;s.scene_origin=0;s.sample_age_ms=16000;T8::HudMeasurements::Format(b,sizeof b,s,1920,1080);assert(strstr(b,"muestra antigua; sin medida actual"));
 puts("PASS: scene/unclassified, stale observation, transformed archive distinct from guest consumption");
}
