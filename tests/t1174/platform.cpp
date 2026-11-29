#include "platform.h"
#include "lift_cpp_ordered_access.h"
#include <sys/auxv.h>
#include <asm/hwcap.h>
#include <sched.h>
#include <unistd.h>
#include <stdio.h>
#include <stdlib.h>
#include <errno.h>
extern "C" {
unsigned long t1134_hwcap=getauxval(AT_HWCAP);
unsigned lift_cpp_access_mode=getenv("T1174_ACCESS_MODE")?strtoul(getenv("T1174_ACCESS_MODE"),nullptr,10):2;
extern const unsigned lift_cpp_rcpc_available=(t1134_hwcap&HWCAP_LRCPC)&&!getenv("T1134_DISABLE_RCPC");
extern const unsigned t1134_rcpc=(t1134_hwcap&HWCAP_LRCPC)&&!getenv("T1134_DISABLE_RCPC");
uint64_t t1134_affinity(){cpu_set_t set;CPU_ZERO(&set);if(sched_getaffinity(0,sizeof set,&set))return 0;uint64_t bits=0;for(unsigned i=0;i<64;i++)if(CPU_ISSET(i,&set))bits|=1ull<<i;return bits;}
unsigned t1134_cpu(){return sched_getcpu();}
long t1134_freq(unsigned cpu){char path[160];snprintf(path,sizeof path,"/sys/devices/system/cpu/cpu%u/cpufreq/scaling_cur_freq",cpu);FILE*f=fopen(path,"r");long value=-1;if(f){if(fscanf(f,"%ld",&value)!=1)value=-1;fclose(f);}return value;}
void t1134_platform_init(){
 if(lift_cpp_access_mode>2)exit(25);
 printf("ACCESS_META requested=%u rcpc_available=%u frozen_before_tests=1\n",lift_cpp_access_mode,lift_cpp_rcpc_available);
 unsigned order[]={5,4,3,2,1,0,6,7};bool pinned=false;
 printf("CAPABILITY hwcap=%lx lrcpc=%u disabled=%u initial_affinity=%llx\n",t1134_hwcap,!!(t1134_hwcap&HWCAP_LRCPC),!!getenv("T1134_DISABLE_RCPC"),(unsigned long long)t1134_affinity());
 for(unsigned cpu:order){cpu_set_t set;CPU_ZERO(&set);CPU_SET(cpu,&set);int rc=sched_setaffinity(0,sizeof set,&set);printf("PIN cpu=%u rc=%d errno=%d\n",cpu,rc,rc?errno:0);if(!rc){pinned=true;break;}}
 if(!pinned||__builtin_popcountll(t1134_affinity())!=1){fprintf(stderr,"no fixed CPU available\n");exit(21);}
 printf("PLATFORM_META affinity=%llx cpu=%u freq_khz=%ld rcpc=%u frozen_before_tests=1\n",(unsigned long long)t1134_affinity(),t1134_cpu(),t1134_freq(t1134_cpu()),t1134_rcpc);fflush(stdout);
}
}
