#include "lift_instrumentation.h"
#include "lift_overlay.h"
#include <switch.h>
#include <stdio.h>
#include <stdint.h>
#include <string.h>
extern uint64_t lift_overlay_disk_read_time(void);

_Static_assert(ApmCpuBoostMode_Normal==0 && ApmCpuBoostMode_Type2==2 && ApmCpuBoostMode_FastLoad==1,"APM ABI");
static unsigned g_clk[3], g_clk_rc = 0xffffffffu;
typedef struct {unsigned mhz[3],rc[3];} ClockSample;
static ClockSample sample_clocks(int force,const char *stage) {
 ClockSample sample={0};
 const uint64_t token=lift_instrumentation_token();if((token&1)&&!force)return sample;
 const PcvModuleId ids[3]={PcvModuleId_CpuBus,PcvModuleId_GPU,PcvModuleId_EMC};
 const PcvModule modules[3]={PcvModule_CpuBus,PcvModule_GPU,PcvModule_EMC};
 u32 hz[3]={0}; Result errors[3]={0}, clkrst_errors[3]={0}; Result ci=clkrstInitialize(), pi=0;
 if(R_SUCCEEDED(ci)) {
  for(unsigned i=0;i<3;i++){ClkrstSession session; errors[i]=clkrstOpenSession(&session,ids[i],3); if(R_SUCCEEDED(errors[i])) { errors[i]=clkrstGetClockRate(&session,&hz[i]); clkrstCloseSession(&session); }}
  clkrstExit();
 } else for(unsigned i=0;i<3;i++)errors[i]=ci;
 for(unsigned i=0;i<3;i++)clkrst_errors[i]=errors[i];
 if(R_FAILED(errors[0])||R_FAILED(errors[1])||R_FAILED(errors[2])) {
  pi=pcvInitialize(); if(R_SUCCEEDED(pi)) {for(unsigned i=0;i<3;i++)if(R_FAILED(errors[i]))errors[i]=pcvGetClockRate(modules[i],&hz[i]); pcvExit();} else for(unsigned i=0;i<3;i++)if(R_FAILED(errors[i]))errors[i]=pi;
 }
 if(!force && !lift_instrumentation_current(token)){if(R_FAILED(errors[0])||R_FAILED(errors[1])||R_FAILED(errors[2]))lift_overlay_log("LIFT_PERF CLOCK_ERROR discarded_generation=%llu cpu_rc=0x%x gpu_rc=0x%x emc_rc=0x%x",(unsigned long long)(token>>1),(unsigned)errors[0],(unsigned)errors[1],(unsigned)errors[2 ]);return sample;}
 Result result=0;for(unsigned i=0;i<3;i++){sample.rc[i]=errors[i];if(R_FAILED(errors[i])) {hz[i]=0; if(!result)result=errors[i];}sample.mhz[i]=hz[i]/1000000u;__atomic_store_n(&g_clk[i],sample.mhz[i],__ATOMIC_RELAXED);}
 __atomic_store_n(&g_clk_rc,(unsigned)result,__ATOMIC_RELEASE);
 lift_overlay_log("LIFT_PERF CLOCK stage=%s ts=%llu clkrst_init_rc=0x%x pcv_init_rc=0x%x clkrst_cpu_rc=0x%x clkrst_gpu_rc=0x%x clkrst_emc_rc=0x%x cpu_rc=0x%x gpu_rc=0x%x emc_rc=0x%x cpu_mhz=%u gpu_mhz=%u emc_mhz=%u",stage,(unsigned long long)armTicksToNs(armGetSystemTick()),(unsigned)ci,(unsigned)pi,(unsigned)clkrst_errors[0],(unsigned)clkrst_errors[1],(unsigned)clkrst_errors[2],(unsigned)errors[0],(unsigned)errors[1],(unsigned)errors[2],hz[0]/1000000u,hz[1]/1000000u,hz[2]/1000000u);
 return sample;
}
uint64_t lift_overlay_clk_gpu_mhz(void) {return __atomic_load_n(&g_clk[1],__ATOMIC_RELAXED);}
void lift_perf_clock_format(char *out,size_t size) {
 snprintf(out,size,"clk_cpu_mhz=%u clk_gpu_mhz=%u clk_emc_mhz=%u clk_rc=0x%x",__atomic_load_n(&g_clk[0],__ATOMIC_RELAXED),__atomic_load_n(&g_clk[1],__ATOMIC_RELAXED),__atomic_load_n(&g_clk[2],__ATOMIC_RELAXED),__atomic_load_n(&g_clk_rc,__ATOMIC_ACQUIRE));
}

static int applied=-1,selected=-1,last_target=-1;
static unsigned attempts,auto_loading;
static unsigned char feedback_lock;
static Result init_rc;
static uint64_t last_attempt,post_due;
static char feedback[768]="Energia: esperando servicio";
static const char *profile_name(int mode){return mode==0?"Normal":mode==2?"Alto":mode==1?"Carga":"Desconocido";}
void lift_perf_status_format(char *out,size_t size){
 if(__atomic_test_and_set(&feedback_lock,__ATOMIC_ACQUIRE)){snprintf(out,size,"Energia: consulta en curso");return;}
 snprintf(out,size,"%s",feedback);__atomic_clear(&feedback_lock,__ATOMIC_RELEASE);
}
static void transition(unsigned selection,int target,uint64_t now){
 ClockSample before=sample_clocks(1,"before");
 Result rc=R_FAILED(init_rc)?init_rc:appletSetCpuBoostMode((ApmCpuBoostMode)target);
 const uint64_t response_ns=armTicksToNs(armGetSystemTick());
 if(R_SUCCEEDED(rc))applied=target;
 last_attempt=response_ns;++attempts;post_due=response_ns+1000000000ull;
 const unsigned operation=(unsigned)appletGetOperationMode();
 lift_overlay_log("OVERLAY APM ts=%llu request_ns=%llu selection=%u requested=%d applied=%d rc=0x%x attempt=%u operation_mode=%u",(unsigned long long)response_ns,(unsigned long long)now,selection,target,applied,(unsigned)rc,attempts,operation);
 ClockSample after=sample_clocks(1,"after");
 while(__atomic_test_and_set(&feedback_lock,__ATOMIC_ACQUIRE)){}
 snprintf(feedback,sizeof feedback,"Solicitado: %s / aplicado: %s\nRespuesta APM rc=%08x / intento %u/3\nAntes CPU %u GPU %u MHz\nConsulta CPU=%08x GPU=%08x\nDespues CPU %u GPU %u MHz\nConsulta CPU=%08x GPU=%08x\n%s",profile_name(target),profile_name(applied),(unsigned)rc,attempts,before.mhz[0],before.mhz[1],before.rc[0],before.rc[1],after.mhz[0],after.mhz[1],after.rc[0],after.rc[1],operation==AppletOperationMode_Console?"Dock / frecuencias consultadas":"Portatil / frecuencias consultadas");
 __atomic_clear(&feedback_lock,__ATOMIC_RELEASE);
 lift_overlay_set_apm_result(applied<0?3:applied==2?1:applied==1?2:0,(unsigned)rc);
}
void lift_perf_boost_start(void) {
 init_rc=appletInitialize();lift_overlay_log("LIFT_PERF appletInitialize rc=0x%x",(unsigned)init_rc);
 selected=0;last_target=0;attempts=0;transition(0,0,armTicksToNs(armGetSystemTick()));
}
void lift_perf_note_open(const char *path){(void)path;}
void lift_perf_overlay_tick(void){
 static uint64_t last_clock,generation=UINT64_MAX;
 uint64_t now=armTicksToNs(armGetSystemTick());
 unsigned mode=lift_overlay_apm_mode();int changed=(int)mode!=selected;
 if(mode==3){uint64_t last=lift_overlay_disk_read_time();uint64_t age=last&&now>=last?now-last:UINT64_MAX;if(age<1000000000ull)auto_loading=1;else if(age>=3000000000ull)auto_loading=0;}else auto_loading=0;
 int target=mode==1?2:mode==2?1:mode==3&&auto_loading?1:0;
 const int target_changed=target!=last_target;
 if(changed||target_changed){selected=mode;last_target=target;attempts=0;}
 if((changed||target_changed||target!=applied)&&attempts<3&&(!attempts||now-last_attempt>=1000000000ull))transition(mode,target,now);
 const uint64_t token=lift_instrumentation_token();if(token!=generation){generation=token;last_clock=0;}
 if(post_due&&now>=post_due){sample_clocks(1,"settled");post_due=0;last_clock=now;}
 else if((lift_instrumentation_full()||lift_overlay_is_open())&&(!last_clock||now-last_clock>=5000000000ull)){sample_clocks(0,"periodic");last_clock=now;}
}
