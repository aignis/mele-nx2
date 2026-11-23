#include "fastclear_memory.h"
#include <cstdio>
#define CHECK(name, condition) do { if (!(condition)) { std::fprintf(stderr,"FAIL case=%s condition=%s\n",name,#condition); return 1; } } while (0)
int main(int argc,char**) {
 FastClearBridge c; unsigned x=0x12345678,y=0;
 auto w=[&](uint64_t a,uint64_t n){return FastClearBridge::write(&c,a,&x,n);};
 CHECK("no_scope",!w(c.cmask,4));
 { FastClearBridge::Scope s(FastClearBridge::Operation::Fill); CHECK("cmask_fill",w(c.cmask,4)); CHECK("decoy_fill",w(c.decoy,4)); CHECK("fill_to_label",!w(c.label,4)); CHECK("fill_to_rt",!w(c.rt,4)); CHECK("fill_cross_low",!w(c.cmask-2,4)); CHECK("fill_cross_high",!w(c.cmask+c.cmask_size-2,4)); }
 { FastClearBridge::Scope s(FastClearBridge::Operation::Eop); CHECK("label_eop",w(c.label,4)); CHECK("eop_to_cmask",!w(c.cmask,4)); }
 CHECK("rt_no_scope",!w(c.rt,4)); CHECK("before_cmask",!w(c.cmask-2,4)); CHECK("after_cmask",!w(c.cmask+c.cmask_size-2,4)); CHECK("partial_label",!w(c.label,1)); CHECK("overflow",!w(UINT64_MAX-1,4));
 CHECK("read_cmask",FastClearBridge::read(&c,c.cmask,&y,4)&&y==x); CHECK("read_rt",FastClearBridge::read(&c,c.rt,&y,4)&&y==0); CHECK("read_unmapped",!FastClearBridge::read(&c,0x1234,&y,4)); CHECK("negative_control",argc==1);
 std::printf("BRIDGE_PASS reads=%llu writes=%llu rejected=%llu\n",(unsigned long long)c.reads,(unsigned long long)c.writes,(unsigned long long)c.rejected); return 0;
}
