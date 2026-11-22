// Dedicated report wrapper. Default libnx boot, no display or consoleInit.
#include <switch.h>
#include <stdio.h>
#include <sys/stat.h>
#include <errno.h>
#ifndef PFOF_BUILD_ID
#error missing build identity
#endif
#define main abi_bank_main
#include "test_guest_context.c"
#undef main
int directed_fp_phase;
int fp_bank_main(void);
static int close_report(FILE *f) {
 int rc=fflush(f);if(ferror(f))rc=-1;
 if(fclose(f))rc=-1;return rc;
}
int main(void) {
 if(!fsdevGetDeviceFileSystem("sdmc") && R_FAILED(fsdevMountSdmc()))return 90;
 if(mkdir("sdmc:/me1-pfof-abi",0777)&&errno!=EEXIST)return 91;
 char dir[192],report[224],failures[224],marker[224];unsigned run;
 for(run=0;run<10000;run++) {
  snprintf(dir,sizeof dir,"sdmc:/me1-pfof-abi/%s-%04u",PFOF_BUILD_ID,run);
  if(!mkdir(dir,0777))break;
  if(errno!=EEXIST)return 92;
 }
 if(run==10000)return 93;
 snprintf(report,sizeof report,"%s/report.txt",dir);
 snprintf(failures,sizeof failures,"%s/failures.txt",dir);
 snprintf(marker,sizeof marker,"%s/complete.txt",dir);
 if(!freopen(report,"w",stdout)||!freopen(failures,"w",stderr))return 94;
 setvbuf(stdout,NULL,_IONBF,0);setvbuf(stderr,NULL,_IONBF,0);
 printf("BUILD %s\nREPORT_VERSION 1\nBEGIN PF_OF_ABI\n",PFOF_BUILD_ID);
 puts("BOOT libnx_default consoleInit=0; OS_thread_case=PC_only; cycles=pending_separate");
 int abi=abi_bank_main();
 printf("BANK_CLOSED ABI result=%d\n",abi);
 directed_fp_phase=1;
 int fp=fp_bank_main();
 printf("BANK_CLOSED FPCR_FPSR result=%d\n",fp);
 int result=(abi||fp)?1:0;
 printf("SUMMARY build=%s ABI=%d FP=%d result=%d\n",PFOF_BUILD_ID,abi,fp,result);
 fprintf(stderr,"FAILURE_SUMMARY build=%s ABI=%d FP=%d result=%d\n",PFOF_BUILD_ID,abi,fp,result);
 int bad_errors=close_report(stderr),bad_report=close_report(stdout);
 if(bad_errors||bad_report)return 95;
 // This marker follows both bank completion and successful report/error closure.
 FILE *done=fopen(marker,"w");if(!done)return 96;
 fprintf(done,"COMPLETE build=%s run=%u ABI=%d FP=%d result=%d reports_closed=1\n",PFOF_BUILD_ID,run,abi,fp,result);
 if(close_report(done))return 97;
 return result;
}
