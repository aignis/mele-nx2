#include "t3059_present.h"
#include <cassert>
#include <stdexcept>
extern "C" void lift_capture_io_report(const char*,int){}
static uint64_t now(){static uint64_t n;return ++n;}
int main(){T3059::Frame f{};f.clock=now;lift_overlap_mark();lift_overlap_admit(1);
 try{f.WaitTicket(73,[]{throw std::runtime_error("ticket");return false;});assert(false);}catch(const std::runtime_error&){}
 assert(f.ticket_count==1 && f.tickets[0].id==73 && f.ticket_ns>0);
 lift_overlap_return(1);FILE* out=fopen("exception.jsonl","w");lift_overlap_dump(out);fclose(out);}
