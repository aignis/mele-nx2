// Reuse the directed NRO's default boot, append-only run directories and closure protocol.
#include <switch.h>
#include <stdio.h>
#include <sys/stat.h>
#include <errno.h>
#ifndef RUNTIME_BUILD_ID
#error missing build identity
#endif
#include "test_runtime_thread_context.c"
static int close_report(FILE *f) {
 int rc=fflush(f);if(ferror(f))rc=-1;
 if(fclose(f))rc=-1;return rc;
}
int main(void) {
 if(!fsdevGetDeviceFileSystem("sdmc")&&R_FAILED(fsdevMountSdmc()))return 90;
 if(mkdir("sdmc:/me1-runtime-thread",0777)&&errno!=EEXIST)return 91;
 char dir[192],report[224],errors[224],marker[224];unsigned run;
 for(run=0;run<10000;run++) {
  snprintf(dir,sizeof dir,"sdmc:/me1-runtime-thread/%s-%04u",RUNTIME_BUILD_ID,run);
  if(!mkdir(dir,0777))break;
  if(errno!=EEXIST)return 92;
 }
 if(run==10000)return 93;
 snprintf(report,sizeof report,"%s/report.txt",dir);
 snprintf(errors,sizeof errors,"%s/failures.txt",dir);
 snprintf(marker,sizeof marker,"%s/complete.txt",dir);
 if(!freopen(report,"w",stdout)||!freopen(errors,"w",stderr))return 94;
 setvbuf(stdout,NULL,_IONBF,0);setvbuf(stderr,NULL,_IONBF,0);
#ifdef RUNTIME_TEST_QUOTA
 const char *mode="quota";
#else
 const char *mode="yield";
#endif
 printf("BUILD %s\nREPORT_VERSION 1\nMODE %s\n",RUNTIME_BUILD_ID,mode);
 int result=runtime_bank_main();
 printf("SUMMARY build=%s mode=%s result=%d\n",RUNTIME_BUILD_ID,mode,result);
 fprintf(stderr,"FAILURE_SUMMARY build=%s result=%d\n",RUNTIME_BUILD_ID,result);
 int bad_errors=close_report(stderr),bad_report=close_report(stdout);
 if(bad_errors||bad_report)return 95;
 FILE *done=fopen(marker,"w");if(!done)return 96;
 fprintf(done,"COMPLETE build=%s run=%u result=%d reports_closed=1\n",RUNTIME_BUILD_ID,run,result);
 if(close_report(done))return 97;
 return result;
}
