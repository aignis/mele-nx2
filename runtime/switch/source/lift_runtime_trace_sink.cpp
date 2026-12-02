/* SPDX-License-Identifier: MIT. Compile once with the uniform renderer trace mode. */
#include "lift_runtime_trace.h"
#if LIFT_RUNTIME_TRACE
#include "t2217_trace.h"
#if !T2217_TRACE
#error Runtime tracing requires the shared renderer capture enabled
#endif
extern "C" int lift_rt_active(void){return T2217::Armed();}
extern "C" void lift_rt_emit(uint64_t kind,uint64_t id,uint64_t generation,uint64_t object,uint64_t value) {
 T2217::Bind context({id,generation});
 T2217::Emit(static_cast<T2217::Kind>(kind),object,value);
}
#endif
