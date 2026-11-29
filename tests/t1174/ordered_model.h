#pragma once
#include "lift_cpp_core_model.h"
#ifdef T1134_EVENTS
void t1134_event(unsigned);
#define LIFT_CPP_SITE_EVENT(k) t1134_event(k)
#endif
#include "lift_cpp_ordered_access.h"
#include "platform.h"
