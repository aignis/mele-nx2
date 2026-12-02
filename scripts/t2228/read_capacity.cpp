#include "t2217_trace.h"
#include <cassert>
#include <cstdio>
int main(){using namespace T2217;assert(Arm());
 for(uint64_t i=0;i<Capacity;++i)Emit(CpEnter,1,i);
 static Event copied[Capacity];
 auto t=std::chrono::steady_clock::now();uint64_t checksum=0;Event e;
 for(uint64_t i=0;i<Capacity;++i){assert(Read(i,copied[i]));}
 auto read_ns=std::chrono::duration_cast<std::chrono::nanoseconds>(std::chrono::steady_clock::now()-t).count();
 for(const auto& row:copied)checksum+=row.serial+row.ns+row.tid+row.kind+row.batch+row.frame+row.object+row.value;
 assert(Attempts()==Capacity && Lost()==0);Emit(CpExit);assert(Attempts()==Capacity+1 && Lost()==1);
 std::printf("PASS read_all_ns=%lld ns_per_row=%.3f copied_bytes=%llu checksum=%llu after_read_attempts=%llu lost=%llu read_reclaims_capacity=0\n",(long long)read_ns,double(read_ns)/Capacity,(unsigned long long)(Capacity*sizeof(Event)),(unsigned long long)checksum,(unsigned long long)Attempts(),(unsigned long long)Lost());
}
