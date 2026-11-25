#include <switch.h>
#include <stdio.h>
#include <stdarg.h>
#include <string.h>
#include <stdint.h>
#include <errno.h>
#include <fcntl.h>
#include <unistd.h>
#include <sys/stat.h>
#include "engine.h"
#include "platform.h"
#include "status.h"
#include "build_id.h"
static PadState pad;
static int fd=-1,io_error,cancelled;
static void record(const char*,...) __attribute__((format(printf,1,2)));
static void record(const char*fmt,...){
 char b[2048];va_list ap;va_start(ap,fmt);int n=vsnprintf(b,sizeof b,fmt,ap);va_end(ap);
 if(n<0 || (unsigned)n>=sizeof b){io_error=EOVERFLOW;return;}
 if(fd<0)return;
 for(int off=0;off<n;){ssize_t wrote=write(fd,b+off,n-off);if(wrote<0 && errno==EINTR)continue;if(wrote<=0){io_error=errno?errno:EIO;break;}off+=(int)wrote;}
}
static void persist(void){if(fd>=0 && fsync(fd))io_error=errno?errno:EIO;}
static int poll(void*arg){(void)arg;if(!appletMainLoop())cancelled=1;padUpdate(&pad);if(padGetButtonsDown(&pad)&HidNpadButton_Plus)cancelled=1;consoleUpdate(NULL);return cancelled;}
int main(int argc,char**argv){
 (void)argc;(void)argv;consoleInit(NULL);padConfigureInput(1,HidNpadStyleSet_NpadStandard);padInitializeDefault(&pad);
 mkdir("sdmc:/me1",0777);fd=open("sdmc:/me1/multicore-litmus.log",O_WRONLY|O_CREAT|O_APPEND,0666);if(fd<0)io_error=errno;
 uint64_t mask=0,begin=p_ticks(),hz=p_frequency();int cores[2]={-1,-1},rc=mc_init(&mask,cores),main_core=-1,main_priority=-1;uint64_t main_mask=0;int self=p_self(&main_core,&main_priority,&main_mask);
 printf("Multicore litmus / %s\n",MC_BUILD_ID);
 printf("12s pending profile; + cancels cleanly\nLog: sdmc:/me1/multicore-litmus.log\n");
 record("\nRUN_BEGIN id=%s ticks=%llu hz=%llu process_mask=0x%llx cores=%d,%d init_rc=%d main_rc=%d main_core=%d priority=%d mask=0x%llx\n",MC_BUILD_ID,(unsigned long long)begin,(unsigned long long)hz,(unsigned long long)mask,cores[0],cores[1],rc,self,main_core,main_priority,(unsigned long long)main_mask);persist();
 if(!rc && (self || main_core!=cores[1] || main_priority!=0x2c || main_mask!=(1ull<<cores[1])))rc=-22;
 int failures=0,ran=0,b1_targets=0,incomplete=0;
 if(!rc && !io_error)for(int phase=0;phase<MC_PHASES;phase++){
  MCResult r;printf("%d/%d running...\r",phase+1,MC_PHASES);consoleUpdate(NULL);
  record("PHASE_BEGIN phase=%d requested_ns=%llu target_B1=%llu\n",phase,(unsigned long long)mc_duration_ns(phase),(unsigned long long)MC_TARGET);persist();
  mc_run(phase,mc_duration_ns(phase),&r,poll,NULL);ran++;
  uint64_t n=UINT64_MAX,bad=0,mp=0;for(int i=0;i<r.workers;i++){if(r.w[i].iterations<n)n=r.w[i].iterations;bad+=r.w[i].bad;mp+=r.w[i].mp_bad;}
  const char*status=mc_status(phase,&r);printf("%s %s n=%llu bad=%llu/%llu\n",r.name,status,(unsigned long long)n,(unsigned long long)bad,(unsigned long long)mp);
  if(phase<3 && r.goal_reached)b1_targets++;
  if(!strcmp(status,"NO_PROGRESS") || !strcmp(status,"NO_HITS") || !strcmp(status,"NO_SAMPLES"))incomplete++;
  record("PHASE_END phase=%d name=%s status=%s start=%llu end=%llu hz=%llu workers=%d error=%d cancelled=%d goal_reached=%d preemption=%d min_iterations=%llu bad=%llu mp_bad=%llu\n",phase,r.name,status,(unsigned long long)r.start,(unsigned long long)r.end,(unsigned long long)r.frequency,r.workers,r.error,r.cancelled,r.goal_reached,r.preemption,(unsigned long long)n,(unsigned long long)bad,(unsigned long long)mp);
  for(int i=0;i<r.workers;i++){MCWorkerResult*w=&r.w[i];record("WORKER phase=%d role=%d iterations=%llu samples=%llu hits=%llu misses=%llu bad=%llu mp_bad=%llu first=%llu last=%llu core=%d priority=%d mask=0x%llx svc_rc=%d final_core=%d final_priority=%d final_mask=0x%llx final_svc_rc=%d first_kind=%d expected=0x%llx observed=0x%llx aux=0x%llx\n",phase,i,(unsigned long long)w->iterations,(unsigned long long)w->samples,(unsigned long long)w->hits,(unsigned long long)w->misses,(unsigned long long)w->bad,(unsigned long long)w->mp_bad,(unsigned long long)w->first,(unsigned long long)w->last,w->core,w->priority,(unsigned long long)w->mask,w->svc_rc,w->final_core,w->final_priority,(unsigned long long)w->final_mask,w->final_svc_rc,w->first_kind,(unsigned long long)w->first_expected,(unsigned long long)w->first_observed,(unsigned long long)w->first_aux);}
  persist();if(r.error || bad || (phase!=MC_WEAK_PHASE && mp))failures++;
  if(r.error || r.cancelled || io_error)break;
 }
 record("RUN_END id=%s ran=%d expected=%d cancelled=%d init_rc=%d failures=%d incomplete=%d b1_targets=%d io_error=%d ticks=%llu\n",MC_BUILD_ID,ran,MC_PHASES,cancelled,rc,failures,incomplete,b1_targets,io_error,(unsigned long long)p_ticks());persist();
 if(fd>=0){if(close(fd))io_error=errno;fd=-1;}
 printf("Done %d/%d; violations=%d init=%d log_errno=%d\n",ran,MC_PHASES,failures,rc,io_error);
#ifdef MC_T38_PENDING
 printf("Pending-only SMOKE; no 1e9 acceptance claimed.\n+ exits.\n");
#else
 printf("B1 >=1e8: %d/3; incomplete: %d\n",b1_targets,incomplete);
 printf("SMOKE != 1e8; weak zero is inconclusive.\nSplit high uses low commit. + exits.\n");
#endif
 consoleUpdate(NULL);
 uint64_t until=p_ticks()+hz*2;
 while(!cancelled && p_ticks()<until){if(poll(NULL))break;p_sleep(10000000);}
 consoleExit(NULL);return rc||failures||io_error||incomplete?1:0;
}
