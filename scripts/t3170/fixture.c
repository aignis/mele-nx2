#define main legacy_main
#include "../../tests/t3015/point_base.c"
#undef main
#include <pthread.h>
#include <sched.h>
static char directory[1024];static atomic_uint tickets,read_in_progress,arm,order;static unsigned marks,scene_done,admitted_order[3];
static void* cp_worker(void* unused){(void)unused;while(!atomic_load_explicit(&arm,memory_order_acquire))sched_yield();for(unsigned i=0;i<3;i++){assert(!atomic_load(&read_in_progress));admitted_order[i]=atomic_fetch_add(&order,1)+1;atomic_fetch_add(&tickets,1);}return 0;}
static int anchors=1;
const char* lift_session_build(void){return "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa";}const char* lift_session_run(void){return "bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb";}
int lift_session_path(char* p,size_t n,const char* file){return snprintf(p,n,"%s/%s",directory,file)>0;}
void lift_session_log_line(const char* line){puts(line);}
int lift_scene_read_guest(void* p,uint64_t a,void* out,size_t n){assert(!tickets);read_in_progress++;int result=rd(p,a,out,n);read_in_progress--;return result;}
const LiftCalLayout* lift_scene_layout(void){return &layout;}int lift_scene_anchors(void){return anchors;}
static void scene_fixture(void){fixture();name_obj(PKG,"BIOA_PRO00");cls(0x6800,"WorldInfo");cls(0x6a00,"BioWorldInfo");u64(0x6a00+0x68,0x6800);cls(0x6c00,"FloatProperty");cls(0x6e00,"BoolProperty");obj(0x18000,0x6a00,"WorldInfo");u32(LEVEL+0x70,2);u64(0x30008,0x18000);u64(0x6a00+0x78,0x21000);prop(0x21000,0x6a00,0x6e00,"bBegunPlay",0x280,4,0x21200);prop(0x21200,0x6a00,0x6c00,"TimeSeconds",0x284,4,0);float seconds=42.5f;memcpy(mem+0x18000+0x284,&seconds,4);u64(0x20000+0x70,0x21400);prop(0x21400,0x5800,0x6000,"PlayerInput",0x290,8,0);u64(PC+0x290,0x19000);}
int main(int argc,char** argv){assert(argc==2||argc==3);snprintf(directory,sizeof directory,"%s",argv[1]);legacy_main();
 scene_fixture();LiftSceneWitness s=lift_cal_scene(rd,0,&layout);assert(s.valid&&s.world_info==0x18000&&s.package_object==PKG&&(s.point.found&CAL_PAWN));assert(!s.properties[0].valid&&!strcmp(s.properties[0].reason,"bool_mask_representation_unaccredited"));assert(s.properties[2].valid&&s.properties[2].metadata.bytes==4);assert(s.properties[5].valid);char json[12288];assert(lift_scene_json(json,sizeof json,&s)>0);puts(json);
 scene_fixture();u64(PAWN+0x220,ENGINE);assert(!lift_cal_scene(rd,0,&layout).valid);
 scene_fixture();u64(0x6a00+0x68,0x6a00);assert(!lift_cal_scene(rd,0,&layout).valid);
 scene_fixture();u32(LEVEL+0x70,4097);assert(!lift_cal_scene(rd,0,&layout).valid);
 scene_fixture();u32(0x21200+0x7c,16);assert(!lift_cal_scene(rd,0,&layout).properties[2].valid);
 scene_fixture();u64(WORLD+0x48,WORLD);assert(!lift_cal_scene(rd,0,&layout).valid);
 scene_fixture();u64(0x100,0);assert(lift_scene_observe(0,0,0,0,0));
 scene_fixture();u64(PAWN+0x220,ENGINE);assert(lift_scene_observe(1,0,0,0,0));
 scene_fixture();if(argc==3)u64(PAWN+0x220,ENGINE);pthread_t worker;assert(!pthread_create(&worker,0,cp_worker,0));marks++;assert(lift_scene_observe(2,1,1000000000,99,1));assert(!lift_scene_observe(2,1,1000000000,99,1));assert(marks==1&&!read_in_progress);scene_done=atomic_fetch_add(&order,1)+1;atomic_store_explicit(&arm,1,memory_order_release);assert(!pthread_join(worker,0));assert(tickets==3&&scene_done==1&&admitted_order[0]==2&&admitted_order[1]==3&&admitted_order[2]==4);puts("ORDER one_mark=1 scene_done=1 ticket_admissions=2,3,4 overlap=0");
 puts("PASS one mark; bounded menu/loading/Normandy observations; reciprocal/WorldInfo/package/type rejects; no reads overlap three measured tickets; manual CP continues on rejected scene");}
