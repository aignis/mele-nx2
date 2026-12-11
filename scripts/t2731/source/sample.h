// SPDX-License-Identifier: GPL-2.0-or-later
#pragma once
#include "eop_clock.h"
namespace TimestampProbe {
struct Samples { uint64_t start{}, start_available{}, end{}, end_available{}; };
struct Interval { uint64_t start{}, end{}, delta{}, delayed_delta{}; };
inline bool Ready(bool ticket_complete, bool query_success, const Samples& s) {
    return ticket_complete && query_success && s.start_available && s.end_available;
}
inline bool CompareAndAdvance(T2720::Clock& clock,const Samples& first,const Samples& delayed,
                             unsigned bits,double period,Interval& out) {
    if (!Ready(true,true,first)||!Ready(true,true,delayed)||first.start!=delayed.start||first.end!=delayed.end) return false;
    auto immediate_clock=clock,delayed_clock=clock;
    auto start=immediate_clock.Convert(first.start,bits,period),end=immediate_clock.Convert(first.end,bits,period);
    auto ds=delayed_clock.Convert(delayed.start,bits,period),de=delayed_clock.Convert(delayed.end,bits,period);
    if(end-start!=de-ds)return false;
    out={start,end,end-start,de-ds};clock=immediate_clock;return true;
}
}
