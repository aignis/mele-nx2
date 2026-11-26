import sys
s=sys.stdin.read();needle='    LiftHleResult local={0};return hle_dispatch_frame(name,a,&local);'
assert s.count(needle)==1
s=s.replace(needle,'''    int direct=str_eq(name,"sceKernelAllocateDirectMemory");
    int flexible=str_eq(name,"sceKernelMapFlexibleMemory");
    if(!direct&&!flexible){LiftHleResult local={0};return hle_dispatch_frame(name,a,&local);}
    uint64_t request=direct?a[3]:a[4];
    LiftMemoryAttempt memory=lift_memory_begin(name,request,0,0,-1,DIRECT_END-direct_next,1,"guest_direct_tail_estimate",0);
    LiftHleResult local={0};uint64_t result=hle_dispatch_frame(name,a,&local);
    lift_memory_end(memory,name,(int64_t)result,0,0,-1,DIRECT_END-direct_next,1,"guest_direct_tail_estimate",0);return result;''')
s='#include "lift_memory_trace.h"\n'+s
sys.stdout.write(s)
