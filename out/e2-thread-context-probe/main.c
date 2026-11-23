#include <switch.h>
#include <stdio.h>
#include <stdint.h>
#include <stdbool.h>
#include <inttypes.h>
#include <string.h>
#include <fcntl.h>
#include <unistd.h>
#include <errno.h>
#ifndef PROBE_ID
#error PROBE_ID required
#endif
extern void known_loop(uint64_t *,uint32_t *);
extern char known_loop_begin[],known_loop_end[];
static uint64_t counter __attribute__((aligned(8)));
static uint32_t stop __attribute__((aligned(4)));
static void worker(void *unused) { (void)unused; known_loop(&counter,&stop); }
typedef struct { Result pause,dump,resume_first,resume_last; uint32_t attempts; uint64_t pause_start,pause_end,dump_start,dump_end,resume_start,resume_end,before,paused,after,pc; bool pause_ok,pc_valid,progress; } Sample;
static Sample run_case(Thread *target, bool negative) {
 Sample s={0}; ThreadContext ctx={0}; Thread invalid={0};
 s.before=__atomic_load_n(&counter,__ATOMIC_ACQUIRE); s.pause_start=armGetSystemTick(); s.pause=threadPause(target); s.pause_end=armGetSystemTick(); s.pause_ok=R_SUCCEEDED(s.pause);
 if(s.pause_ok) {
  s.paused=__atomic_load_n(&counter,__ATOMIC_ACQUIRE); s.dump_start=armGetSystemTick();
  s.dump=threadDumpContext(&ctx,negative?&invalid:target); s.dump_end=armGetSystemTick();
  if(R_SUCCEEDED(s.dump) && !negative){s.pc=ctx.pc.x;s.pc_valid=true;}
  s.resume_start=armGetSystemTick();
  do { s.resume_last=threadResume(target); if(!s.attempts)s.resume_first=s.resume_last; s.attempts++; } while(R_FAILED(s.resume_last));
  s.resume_end=armGetSystemTick();
 }
 for(unsigned i=0;i<100;i++){svcSleepThread(1000000);s.after=__atomic_load_n(&counter,__ATOMIC_ACQUIRE);if(s.after>s.paused && s.pause_ok){s.progress=true;break;}}
 return s;
}
static void report(FILE *f,const char *name,const Sample *s) {
 fprintf(f,"CASE %s pause=0x%08x pause_ok=%d dump=0x%08x pc_valid=%d pc=0x%016" PRIx64 " resume_first=0x%08x resume_last=0x%08x attempts=%u progress=%d before=%" PRIu64 " paused=%" PRIu64 " after=%" PRIu64 " ticks=%" PRIu64 ",%" PRIu64 ",%" PRIu64 ",%" PRIu64 ",%" PRIu64 ",%" PRIu64 "\n",name,s->pause,s->pause_ok,s->dump,s->pc_valid,s->pc,s->resume_first,s->resume_last,s->attempts,s->progress,s->before,s->paused,s->after,s->pause_start,s->pause_end,s->dump_start,s->dump_end,s->resume_start,s->resume_end);
}
int main(void) {
 Thread t={0}; Result create=threadCreate(&t,worker,NULL,NULL,0x10000,0x2b,-2),start=0xffffffff,joined=0xffffffff,closed=0xffffffff; Sample good={0},bad={0};
 if(R_SUCCEEDED(create)){start=threadStart(&t);if(R_SUCCEEDED(start)) {svcSleepThread(10000000);good=run_case(&t,false);bad=run_case(&t,true);__atomic_store_n(&stop,1,__ATOMIC_RELEASE);joined=threadWaitForExit(&t);} closed=threadClose(&t);}
 bool in_range=good.pc_valid && good.pc>=(uintptr_t)known_loop_begin && good.pc<(uintptr_t)known_loop_end;
 bool pass=R_SUCCEEDED(create)&&R_SUCCEEDED(start)&&good.pause_ok&&R_SUCCEEDED(good.dump)&&good.progress&&in_range&&bad.pause_ok&&R_FAILED(bad.dump)&&!bad.pc_valid&&bad.pc==0&&bad.progress&&R_SUCCEEDED(joined)&&R_SUCCEEDED(closed);
 consoleInit(NULL);printf("%s %s\nPress + to exit\n",PROBE_ID,pass?"PASS":"FAIL");
 char path[192];FILE *f=NULL;int run=-1;for(int i=0;i<1000;i++){snprintf(path,sizeof path,"sdmc:/%s-%03d.txt",PROBE_ID,i);int fd=open(path,O_WRONLY|O_CREAT|O_EXCL,0666);if(fd>=0){f=fdopen(fd,"w");if(!f)close(fd);else run=i;break;} if(errno!=EEXIST)break;}
 if(f){fprintf(f,"ID %s run=%03d tick_hz=%" PRIu64 " loop_begin=0x%016" PRIxPTR " loop_end=0x%016" PRIxPTR "\n",PROBE_ID,run,armGetSystemTickFreq(),(uintptr_t)known_loop_begin,(uintptr_t)known_loop_end);fprintf(f,"THREAD create=0x%08x start=0x%08x join=0x%08x close=0x%08x\n",create,start,joined,closed);report(f,"positive",&good);report(f,"invalid_handle",&bad);fprintf(f,"COMPLETE %s in_range=%d\n",pass?"PASS":"FAIL",in_range);fflush(f);fclose(f);}
 PadState pad;padConfigureInput(1,HidNpadStyleSet_NpadStandard);padInitializeDefault(&pad);while(appletMainLoop()){padUpdate(&pad);if(padGetButtonsDown(&pad)&HidNpadButton_Plus)break;consoleUpdate(NULL);}consoleExit(NULL);return pass?0:1;
}
