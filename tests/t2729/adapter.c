/* SYNTHETIC host clock, hash, memory and session. Tests real adapter control flow. */
#include <assert.h>
#include <stdio.h>
#include <time.h>
#include <stdint.h>
#include <string.h>
static uint64_t test_us=1000000;
int cal_test_clock_gettime(clockid_t id,struct timespec *s){assert(id==CLOCK_MONOTONIC);s->tv_sec=test_us/1000000;s->tv_nsec=(test_us%1000000)*1000;return 0;}
uint64_t armGetSystemTick(void){return test_us*1000;}
static unsigned char arena[1024];uint8_t *guest=arena;
const char *lift_session_build(void){return "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa";}
const char *lift_session_run(void){return "SYNTHETIC_ADAPTER_NOT_PHYSICAL";}
int lift_session_path(char *p,size_t n,const char *name){return snprintf(p,n,"%s",name)>0;}
void lift_session_log_line(const char *line){puts(line);}
int lift_diag_enabled(void){return 0;}
#include "lift_calibration_switch.c"
static void delivered(uint64_t t,unsigned b,int valid){
 unsigned char p[112]={0};p[4]=p[5]=p[6]=p[7]=128;p[76]=1;
 memcpy(p,&b,4);memcpy(p+80,&t,8);lift_calibration_delivered(p,valid);
}
int main(int argc,char **argv){
 assert(argc==2);const char *mode=argv[1];
 if(!strcmp(mode,"early"))delivered(test_us,0,1);
 lift_calibration_init();lift_calibration_init(); /* repeat init is harmless */
 delivered(test_us, !strcmp(mode,"held")?0x4000:0,1);
 test_us+=100000;delivered(test_us,0x4000,strcmp(mode,"clock")!=0);
 test_us+=200000;delivered(test_us,0,1);
 if(!strcmp(mode,"overflow"))for(unsigned i=0;i<140;i++)delivered(++test_us,(i&1)?0:0x4000,1);
 if(!strcmp(mode,"reversal"))delivered(test_us-1,0x4000,1);
 if(!strcmp(mode,"contention")){atomic_flag_test_and_set(&capture.busy);delivered(++test_us,0x4000,1);atomic_flag_clear(&capture.busy);}
 test_us=4000000;lift_calibration_marker(1,test_us*1000);
 assert(atomic_load(&initialized)==2);
 if(!strcmp(mode,"off"))assert(!output&&!atomic_load(&active));
 return 0;
}
