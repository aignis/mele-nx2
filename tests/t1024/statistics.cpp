#include "lift_instrumentation.h"
#include "t400_metrics.h"
#include "t376_metrics.h"
#include "t31_metrics.h"
#include "t63_submit_gate.h"
#include <cassert>
#include <cstdio>
extern "C" void t8_diag_reset(){}
int main(){
 lift_instrumentation_set(1);
 T400::uploads_mutex.lock();T400::Upload(1);assert(T400::Top().empty());T400::uploads_mutex.unlock();
 for(unsigned i=0;i<10000;++i){++T400::staging;T376::flush_bytes+=4096;T31::Peak(T31::va_peak,999);}
 assert(T400::staging==0 && T376::flush_bytes==0 && T31::va_peak==0);T31::CheckVA(10,20,100);assert(T31::va_peak==0);
 T63::row_mutex.lock();T63::Submitted(1,true);{T63::WaitScope scope{1};assert(T63::gate_wait && T63::gate_tick==1);T63::Result(0);}assert(!T63::gate_wait);T63::row_mutex.unlock();assert(T63::row_seq==0 && T63::waits==0);
 lift_instrumentation_set(0);T63::Submitted(2,true);{T63::WaitScope a{2};assert(T63::gate_wait);lift_instrumentation_set(1);{T63::WaitScope b{3};assert(T63::gate_tick==3);}assert(T63::gate_tick==2);T63::Result(0);}assert(!T63::gate_wait && T63::attempts==0);
 lift_instrumentation_set(0);T400::Upload(10);assert(T400::Top().size()==1);++T400::staging;assert(T400::staging==1);
 lift_instrumentation_set(1);lift_instrumentation_set(0);assert(T400::Top().empty());T400::Upload(20);auto top=T400::Top();assert(top.size()==1 && top[0].first==20);
 puts("PASS classified counters, 10000 light updates omitted, no map/row mutex acquisition, gate ownership/nesting, generation map reset, valid CheckVA");}
