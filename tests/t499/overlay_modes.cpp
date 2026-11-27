#include "t8_diag_switches.h"
#include <cassert>
#include <cstring>
#include "t8_overlay_bridge.inc"
extern "C" int t8_diag_dump_snapshot(){return 0;}
extern "C" T8DiagShaderOptions t8_diag_shader_options(){return {};}
static unsigned value=T8_HASH_TRACKED;
extern "C" unsigned t8_diag_get(unsigned){return value;}
extern "C" int t8_diag_set(unsigned,unsigned v){value=v;return 0;}
int main(){char b[96]; const unsigned expected[]={T8_HASH_SCOPED,T8_HASH_SAMPLED,T8_HASH_OFF,T8_HASH_TRACKED};
for(auto v:expected){lift_overlay_diagnostic_action(T8_DIAG_HASH,1);assert(value==v);}
lift_overlay_diagnostic_action(T8_DIAG_HASH,-1);assert(value==T8_HASH_OFF);
lift_overlay_diagnostic_line(T8_DIAG_HASH,b,sizeof b);assert(strstr(b,"Control texturas Off"));}
