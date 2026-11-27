#include "t577_progress.h"
#include <cstdio>
extern "C" void lift_overlay_log(const char*, ...) __attribute__((weak));
extern "C" unsigned lift_overlay_diagnostic_count(void) { return 8; }
extern "C" void lift_overlay_diagnostic_line(unsigned index, char* dst, size_t size) {
    if (!dst || !size) return;
    static const char* names[] = {"EOP", "Control texturas", "COMPUTE", "GC"};
    static const char* values[][5] = {{"Deferred","Finish"},{"Scoped","Full","Sampled","Off","Tracked"},{"BaseAddr","RangeOverlap"},{"Default","Aggressive","Relaxed"}};
    if (index < 4) std::snprintf(dst,size,"%s %s",names[index],values[index][t8_diag_get(index)]);
    else if(index == 4) { auto s=t8_diag_shader_options(); std::snprintf(dst,size,"SHADERS: M%u L%u (REINICIO)",s.mrt_remap,s.lds_barriers); }
    else if(index==7) std::snprintf(dst,size,"%s rechazos=%u",T577::Status(),T577::rejected.load());
    else std::snprintf(dst,size,"%s",index==5 ? "DUMP SNAPSHOT" : "");
}
extern "C" void lift_overlay_diagnostic_action(unsigned index, int delta) {
    if(index < 4 && delta) {
        const int counts[]={2,5,2,3};
        if(index==T8_DIAG_HASH) {
            const uint32_t modes[]={T8_HASH_TRACKED,T8_HASH_SCOPED,T8_HASH_SAMPLED,T8_HASH_OFF};
            int pos=0; for(int i=0;i<4;++i) if(modes[i]==t8_diag_get(index)) pos=i;
            t8_diag_set(index,modes[(pos+delta%4+4)%4]);
        } else {
        const int next=(int(t8_diag_get(index))+delta%counts[index]+counts[index])%counts[index];
        t8_diag_set(index,next);
        }
        char line[96]; lift_overlay_diagnostic_line(index,line,sizeof line);
        if(lift_overlay_log) lift_overlay_log("DIAG %s",line);
    } else if(index==7) { T577::Request();
    } else if(index==5) {
        const int rc=t8_diag_dump_snapshot();
        if(lift_overlay_log) lift_overlay_log("DIAG DUMP SNAPSHOT rc=%d",rc);
    }
}
