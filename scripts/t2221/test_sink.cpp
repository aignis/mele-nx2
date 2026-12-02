#include "lift_runtime_trace.h"
#include "t2217_trace.h"
#include <cassert>
int main(){assert(T2217::Arm());T2217::current={71,72};lift_rt_emit(LIFT_RT_GNM,4,9,0x1234,17);assert(T2217::current.batch==71 && T2217::current.frame==72);T2217::Event event;assert(T2217::Read(0,event));assert(event.tid && event.ns && event.kind==LIFT_RT_GNM && event.batch==4 && event.frame==9 && event.object==0x1234 && event.value==17);T2217::Stop();assert(T2217::Sealed());auto n=T2217::Attempts();lift_rt_emit(LIFT_RT_GNM,4,9,0x1234,17);assert(T2217::Attempts()==n);}
