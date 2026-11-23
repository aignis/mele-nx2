#include "backend_fixture.h"
#include <cstdlib>
#include <iostream>
static void check(bool ok,const char* message){if(!ok){std::cerr<<message<<'\n';std::exit(1);}}
static void reset(){records.clear();events.clear();errors.clear();during_submit={};fail_drain=false;}
static LiftVcSpan span(u32* words,u32 n=1){return {0x500000,words,n};}
int main(){
 u32 dw[3]={11,22,33},cw[3]={101,202,303};LiftVcSpan d[3]={span(dw),span(dw+1),span(dw+2)};
 LiftVcSpan c[3]={{0,nullptr,0},span(cw+1),{0,nullptr,0}};
 reset();check(lift_vc_submit_gfx(d,3,c,3)==0,"mixed CCB failed");
 check(records.size()==3 && records[0].dcb==std::vector<u32>{11} && records[1].dcb==std::vector<u32>{22} && records[2].dcb==std::vector<u32>{33},"DCB index/order changed");
 check(records[0].ccb.empty() && records[1].ccb==std::vector<u32>{202} && records[2].ccb.empty(),"CCB middle index compacted");
 check(events==std::vector<std::string>{"submit","drain","submit","drain","submit","drain"},"drain not per-submit");
 c[0]=span(cw);c[1]={0,nullptr,0};c[2]=span(cw+2);
 reset();during_submit=[&]{dw[1]=999;cw[2]=999;};
 check(lift_vc_submit_gfx(d,3,c,3)==0,"lifetime run failed");
 check(records[1].dcb==std::vector<u32>{22} && records[2].ccb==std::vector<u32>{303},"span ownership not copied before submit");
 dw[1]=22;cw[2]=303;
 reset();check(lift_vc_submit_gfx(d,3,nullptr,0)==0 && records.size()==3,"absent CCB rejected");
 c[0]={0xdeadbeef,nullptr,0};c[1]={0,nullptr,0};c[2]={0,nullptr,0};
 reset();check(lift_vc_submit_gfx(d,3,c,3)==0 && records[0].ccb.empty(),"zero CCB with unused address rejected");
 auto invalid=[&](const char* expected){check(records.empty() && events.empty(),"invalid input partially submitted");check(errors.size()==1 && errors[0].find(expected)!=std::string::npos,"error invisible or missing index");};
 d[1]={0,nullptr,0};c[1]=span(cw+1);
 reset();check(lift_vc_submit_gfx(d,3,c,3)!=0,"empty DCB with valid CCB silently dropped");invalid("DCB[1]");
 c[1]={0,nullptr,0};reset();check(lift_vc_submit_gfx(d,3,c,3)!=0,"empty DCB accepted");invalid("DCB[1]");d[1]=span(dw+1);
 c[2]={0x500000,nullptr,1};reset();check(lift_vc_submit_gfx(d,3,c,3)!=0,"null valid-length CCB silently discarded");invalid("CCB[2]");c[2]=span(cw+2);
 reset();check(lift_vc_submit_gfx(d,3,c,2)!=0,"compact CCB array accepted");invalid("retain every DCB index");
 reset();check(lift_vc_submit_gfx(nullptr,3,c,3)!=0,"null DCB array accepted");invalid("DCB array required");
 reset();check(lift_vc_submit_gfx(d,3,nullptr,3)!=0,"null CCB array accepted");invalid("retain every DCB index");
 d[2]=span(dw+2,0x100000);reset();check(lift_vc_submit_gfx(d,3,nullptr,0)!=0,"oversized DCB accepted");invalid("DCB[2]");d[2]=span(dw+2);
 c[2]=span(cw+2,0x100000);reset();check(lift_vc_submit_gfx(d,3,c,3)!=0,"oversized CCB accepted");invalid("CCB[2]");c[2]=span(cw+2);
 d[1].guest_addr=0x800000;reset();check(lift_vc_submit_gfx(d,3,nullptr,0)!=0,"out-of-range DCB accepted");invalid("DCB[1]");d[1]=span(dw+1);
 reset();check(lift_vc_submit_gfx(d,0,nullptr,0)==0 && records.empty(),"zero count with DCB array differs from upstream");
 reset();check(lift_vc_submit_gfx(nullptr,0,nullptr,0)==0 && events.empty(),"bridge zero-frame ABI rejected");
 d[1].guest_addr=0x500001;reset();check(lift_vc_submit_gfx(d,3,nullptr,0)==0,"unaligned guest metadata rejected despite owned aligned words");d[1]=span(dw+1);
 reset();fail_drain=true;check(lift_vc_submit_gfx(d,3,nullptr,0)!=0,"drain error hidden");check(events==std::vector<std::string>{"submit","drain"} && errors.size()==1,"continued after failed drain");
 std::cout<<"PASS original-index spans, mixed three-index ordering, upstream empties, ownership, visible errors and synchronous drain\n";
}
