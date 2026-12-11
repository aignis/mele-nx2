/* SYNTHETIC typed object graph, never a game/save/console memory dump. */
#include "lift_calibration.h"
#include <assert.h>
#include <math.h>
#include <stdio.h>
#include <string.h>
static unsigned char mem[1048576];
static unsigned next_name,loc_reads,mutate,fail_read;
static const uint64_t WORLD=0x10000,ENGINE=0x11000,LEVEL=0x12000,PC=0x13000,PAWN=0x14000,PKG=0x15000,SAVE=0x16000;
static void u64(uint64_t a,uint64_t v){memcpy(mem+a,&v,8);}
static void u32(uint64_t a,uint32_t v){memcpy(mem+a,&v,4);}
static int rd(void *arg,uint64_t at,void *out,size_t n){
 (void)arg;assert(at&&at<sizeof mem&&n<=sizeof mem-at);
 if(fail_read)return 0;
 if(at==PAWN+0x240&&++loc_reads==2&&mutate)mem[at]^=1;
 memcpy(out,mem+at,n);return 1;
}
static void name_obj(uint64_t obj,const char *s){
 unsigned id=(++next_name)*128;u32(obj+0x50,id);strcpy((char*)mem+0x80000+id+12,s);
}
static void obj(uint64_t at,uint64_t cls,const char *name){u64(at+0x58,cls);name_obj(at,name);}
static void cls(uint64_t at,const char *name){obj(at,0x5000,name);u32(at+0x80,0x400);}
static void prop(uint64_t at,uint64_t owner,uint64_t type,const char *name,unsigned offset,unsigned size,uint64_t next){
 obj(at,type,name);u64(at+0x48,owner);u64(at+0x70,next);u32(at+0x78,1);u32(at+0x7c,size);u32(at+0x8c,offset);
}
static LiftCalLayout layout={.image_size=0x4000,.arena_size=sizeof mem,.world_slot=0x100,.engine_slot=0x108,.names=0x200};
static void fixture(void){
 memset(mem,0,sizeof mem);next_name=loc_reads=mutate=fail_read=0;u64(0x200,0x80000);
 cls(0x5000,"Class");cls(0x5200,"World");cls(0x5400,"SFXEngine");cls(0x5600,"Level");cls(0x5800,"BioPlayerController");cls(0x5a00,"SFXPawn_Player");cls(0x5c00,"Package");cls(0x5e00,"SFXSaveGame");cls(0x6000,"ObjectProperty");cls(0x6200,"StructProperty");cls(0x6400,"StrProperty");
 obj(WORLD,0x5200,"TheWorld");obj(ENGINE,0x5400,"Engine");obj(LEVEL,0x5600,"PersistentLevel");obj(PC,0x5800,"Controller");obj(PAWN,0x5a00,"Player");obj(PKG,0x5c00,"SYNTHETIC_PACKAGE");obj(SAVE,0x5e00,"Save");
 u64(0x100,WORLD);u64(0x108,ENGINE);u64(WORLD+0x48,PKG);u64(WORLD+0x90,LEVEL);u64(LEVEL+0x68,0x30000);u32(LEVEL+0x70,1);u32(LEVEL+0x74,2);u64(0x30000,PC);u64(ENGINE+0x278,SAVE);
 u64(0x5800+0x78,0x20000);prop(0x20000,0x5800,0x6000,"Pawn",0x200,8,0);
 u64(0x5a00+0x78,0x20200);prop(0x20200,0x5a00,0x6000,"Controller",0x220,8,0x20400);prop(0x20400,0x5a00,0x6200,"Location",0x240,12,0x20600);prop(0x20600,0x5a00,0x6200,"Rotation",0x24c,12,0);
 u64(0x5e00+0x78,0x20800);prop(0x20800,0x5e00,0x6400,"m_sMapName",0x180,16,0);
 u64(PC+0x200,PAWN);u64(PAWN+0x220,PC);
 float xyz[3]={123.5f,-44.0f,8.0f};memcpy(mem+PAWN+0x240,xyz,12);u32(PAWN+0x24c,100);u32(PAWN+0x250,200);u32(PAWN+0x254,300);
 u64(SAVE+0x180,0x32000);u32(SAVE+0x188,9);u32(SAVE+0x18c,9);
 const char *map="MapNOR01";for(unsigned i=0;i<9;i++){uint16_t c=map[i];memcpy(mem+0x32000+2*i,&c,2);}
}
static LiftCalPoint point(void){LiftCalPoint p=lift_cal_point(rd,0,&layout);assert(p.identity.reads<=LIFT_CAL_READS&&p.identity.bytes<=LIFT_CAL_BYTES);return p;}
int main(void){
 fixture();LiftCalPoint p=point();assert(p.found==63&&!strcmp(p.map,"MapNOR01")&&!strcmp(p.package,"SYNTHETIC_PACKAGE"));assert(p.pawn_offset==0x200&&p.location_offset==0x240);assert(!strcmp(p.errors[6],"source_transform_layout_unaccredited"));
 fixture();fail_read=1;assert(!point().found);
 fixture();u64(0x100,UINT64_MAX);assert(!point().found);
 fixture();u64(PKG+0x48,WORLD);assert(!(point().found&CAL_PACKAGE));
 fixture();u64(ENGINE+0x280,SAVE);assert(!(point().found&CAL_MAP));
 fixture();u32(0x20800+0x7c,8);assert(!(point().found&CAL_MAP));
 fixture();u32(SAVE+0x188,5000);assert(!(point().found&CAL_MAP));
 fixture();mem[0x32000]=34;assert(!(point().found&CAL_MAP));
 fixture();u32(LEVEL+0x70,4097);assert(!(point().found&CAL_CONTROLLER));
 fixture();u32(LEVEL+0x70,2);u64(0x30008,PC);assert(!(point().found&CAL_CONTROLLER));
 fixture();u32(LEVEL+0x70,2);u64(0x30008,UINT64_MAX);assert(!(point().found&CAL_CONTROLLER));
 fixture();u64(PAWN+0x220,ENGINE);assert(!(point().found&CAL_PAWN));
 fixture();u64(0x20000+0x48,0x5a00);assert(!(point().found&CAL_PAWN));
 fixture();u32(0x20000+0x8c,0x3ff);assert(!(point().found&CAL_PAWN));
 fixture();u64(0x20000+0x58,0x6200);assert(!(point().found&CAL_PAWN));
 fixture();u64(0x20400+0x70,0x20400);assert(!(point().found&CAL_TRANSFORM));
 fixture();u32(0x20400+0x7c,16);assert(!(point().found&CAL_TRANSFORM));
 fixture();u32(PAWN+0x240,0x7fc00000);assert(!(point().found&CAL_TRANSFORM));
 fixture();mutate=1;assert(!point().found);
 fixture();u32(LEVEL+0x70,4096);u32(LEVEL+0x74,4096);for(unsigned i=0;i<4096;i++)u64(0x30000+8ull*i,PC);p=point();
#ifdef LEGACY
 assert(!p.found&&!strcmp(p.errors[0],"read_budget_exhausted"));
#else
 assert(!(p.found&CAL_CONTROLLER)&&p.identity.reads<LIFT_CAL_READS); /* duplicate controllers remain rejected */
#endif
 puts("PASS SYNTHETIC point extraction plus19 rejections; bounded reads; no readiness or saved-transform equivalence claimed");
 return 0;
}
