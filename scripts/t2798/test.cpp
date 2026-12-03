// SPDX-License-Identifier: GPL-2.0-or-later
#include "t2798_gpu_ops.h"
#include <cassert>
int main(){
 T2798::Ring r;
 auto a=r.Begin(T2798::Operation::BufferCopy),b=r.Begin(T2798::Operation::Detile);
 assert(a&&b&&a!=b);assert(!r.Ready(0,100));
 assert(r.End(a));assert(!r.End(a));r.Submit(7);
 assert(r.slots[0].ticket==7&&r.slots[0].operation==T2798::Operation::BufferCopy);
 assert(r.slots[1].state==1&&r.slots[1].ticket==0); // open operation not assigned accidentally
 assert(!r.Ready(0,6)&&r.Ready(0,7));
 assert(!r.Recycle(0,a>>8,false,true));assert(!r.Recycle(0,a>>8,true,false));
 assert(!r.Recycle(0,999,true,true));assert(r.Recycle(0,a>>8,true,true));
 auto c=r.Begin(T2798::Operation::ImageCopy);assert(c!=a);assert(!r.End(a));assert(r.End(c));
 assert(r.End(b));r.Submit(8);assert(r.slots[0].ticket==8&&r.slots[1].ticket==8);
 assert(r.slots[1].operation==T2798::Operation::Detile);
 // No rollover can steal unsubmitted or in-flight slots, even if GPU stalls.
 for(unsigned i=2;i<T2798::Ring::Count;++i)assert(r.Begin(T2798::Operation::BufferCopy));
 assert(!r.Begin(T2798::Operation::Detile)&&r.dropped==1);
 assert(!r.Recycle(1,b>>8,true,false));assert(r.LastTicket()==8);
 assert(!r.End(255));
}
