#include "lift_runtime_trace.h"
#include <switch.h>
#include "lift_native_registry.inc"
/* No guest slots instantiated by this bank. Native provider is the candidate. */
void lift_threads_trace_snapshot(void){lift_rt_native_snapshot();}
void lift_threads_trace_snapshot_final(void){lift_rt_native_snapshot();}
