
#include "lift_overlay.h"
#include "lift_t633_queue.h"
#include <cassert>
#include <cstdio>
extern "C" void t8_diag_reset(){}
unsigned lines;int sink(const char*,size_t){++lines;return 1;}
int main(){assert(lift_t633_enqueue("old",3));lift_instrumentation_set(1);assert(!lift_t633_enqueue("off",3));lift_t633_drain(sink);assert(!lines);lift_instrumentation_set(0);assert(lift_t633_enqueue("old2",4));lift_instrumentation_set(1);lift_instrumentation_set(0);lift_t633_drain(sink);assert(!lines);assert(lift_t633_enqueue("new",3));lift_t633_drain(sink);assert(lines==1);puts("PASS actual SPSC queue: light disables producer, old generations discarded, resume");}
