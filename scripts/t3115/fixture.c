#define main prior_main
#include "../../tests/t3015/point_base.c"
#undef main
static void inherited(void){fixture();cls(0x6600,"ControllerBase");u64(0x5800+0x68,0x6600);u64(0x5800+0x78,0);u64(0x6600+0x78,0x20000);u64(0x20000+0x48,0x6600);}
static void check(const char *reason,int valid){
 LiftCalPoint p=point();assert(!!(p.found&CAL_PAWN)==valid);assert(!strcmp(p.pawn_diagnostic.reason,reason));
 assert(p.pawn_diagnostic.object_class==0x5800&&p.pawn_diagnostic.declaring_class==0x6600&&p.pawn_diagnostic.depth==1&&p.pawn_diagnostic.property==0x20000);
 char json[1024];int n=lift_cal_pawn_diagnostic_json(json,sizeof json,&p.pawn_diagnostic);assert(n>0&&n<(int)sizeof json);puts(json);
}
int main(void){
 prior_main();inherited();check("",1);
 inherited();u64(0x20000+0x58,0x6200);u32(0x20000+0x8c,0x3ff);check("property_type",0);
 inherited();u64(0x20000+0x48,0x5800);u64(0x20000+0x58,0x6200);check("property_owner",0);
 inherited();u32(0x20000+0x8c,0x3ff);check("property_offset",0);
 inherited();u32(0x20000+0x8c,UINT32_MAX);check("property_offset",0);
 inherited();u64(0x20000+0x48,UINT64_MAX);check("property_owner",0);
 puts("PASS inherited Pawn; first cause retained; type/owner/offset distinct; bounded reads");
}
