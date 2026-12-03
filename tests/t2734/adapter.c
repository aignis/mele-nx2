/* SYNTHETIC integration of typed graph, adapter JSON and real host SHA256. */
#define main point_test_main
#define u32 fixture_u32
#include "point.c"
#undef main
#undef u32
#include <time.h>
static uint64_t test_us=1000000;
int cal_test_clock_gettime(clockid_t id,struct timespec *s){assert(id==CLOCK_MONOTONIC);s->tv_sec=test_us/1000000;s->tv_nsec=(test_us%1000000)*1000;return 0;}
uint64_t armGetSystemTick(void){return test_us*1000;}
uint8_t *guest=mem;
const char *lift_session_build(void){return "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa";}
const char *lift_session_run(void){return "SYNTHETIC_POINT_NOT_PHYSICAL";}
int lift_session_path(char *p,size_t n,const char *name){return snprintf(p,n,"%s",name)>0;}
void lift_session_log_line(const char *line){puts(line);}
int lift_diag_enabled(void){return 0;}
#include "lift_calibration_switch.c"
static void delivered(uint64_t t,unsigned b){
 unsigned char p[112]={0};p[4]=p[5]=p[6]=p[7]=128;p[76]=1;
 memcpy(p,&b,4);memcpy(p+80,&t,8);lift_calibration_delivered(p,1);
}
int main(int argc,char **argv){
 assert(argc==2);fixture();
 if(!strcmp(argv[1],"missing_map"))u64(ENGINE+0x278,0);
 if(!strcmp(argv[1],"bad_transform"))fixture_u32(PAWN+0x240,0x7fc00000);
 lift_calibration_init();delivered(test_us,0);
 delivered(test_us+100000,0x4000);delivered(test_us+300000,0);
 test_us=4000000;lift_calibration_marker(1,test_us*1000);return 0;
}
