// Fixture-only SD sinks: a private serialized report and a separate UI-owned CHECK journal.
#include <switch.h>
#include <stdio.h>
#include <sys/stat.h>
#include <errno.h>
#ifndef RUNTIME_BUILD_ID
#error missing build identity
#endif
#include "runtime_thread_report.h"
#include "test_runtime_thread_context.c"
static int checked_file(const char *path, const char *text, int marker) {
 FILE *f=fopen(path,"wx");if(!f)return -1;
 int bad=setvbuf(f,NULL,_IONBF,0);
 if(!bad&&fwrite(text,1,strlen(text),f)!=strlen(text))bad=-1;
 if(fflush(f)||ferror(f))bad=-1;
 if(fclose(f))bad=-1;
 if((!marker&&RUNTIME_REPORT_FAULT==9)||(marker&&RUNTIME_REPORT_FAULT==10))bad=-1;
 return bad;
}
int main(void) {
 if(!fsdevGetDeviceFileSystem("sdmc")&&R_FAILED(fsdevMountSdmc()))return 90;
 if(mkdir("sdmc:/me1-runtime-thread",0777)&&errno!=EEXIST)return 91;
 char dir[192],report[224],errors[224],marker[224],journal[224],temporary[224];unsigned run;
 for(run=0;run<10000;run++) {
  snprintf(dir,sizeof dir,"sdmc:/me1-runtime-thread/%s-%04u",RUNTIME_BUILD_ID,run);
  if(!mkdir(dir,0777))break;
  if(errno!=EEXIST)return 92;
 }
 if(run==10000)return 93;
 snprintf(report,sizeof report,"%s/report.txt",dir);
 snprintf(errors,sizeof errors,"%s/failures.txt",dir);
 snprintf(marker,sizeof marker,"%s/complete.txt",dir);
 snprintf(temporary,sizeof temporary,"%s/complete.partial",dir);
 snprintf(journal,sizeof journal,"%s/checks.log",dir);
 if(runtime_report_open(report))return 94;
#ifdef RUNTIME_TEST_QUOTA
 const char *mode="quota";
#else
 const char *mode="yield";
#endif
 runtime_report_printf("BUILD %s\nREPORT_VERSION 2\nMODE %s\n",RUNTIME_BUILD_ID,mode);
 int result=runtime_bank_main();
 runtime_report_printf("SUMMARY build=%s mode=%s result=%d\n",RUNTIME_BUILD_ID,mode,result);
 // Independent fd/offset: main is sole writer, after the runtime OS thread has joined.
 int bad_checks=runtime_checks_write(journal,RUNTIME_BUILD_ID,mode,result);
 int bad_report=runtime_report_close();
 unsigned io_errors=runtime_report_errors();
 char text[512];
 snprintf(text,sizeof text,"FAILURE_SUMMARY build=%s result=%d io_errors=%u checks_closed=%u\n",RUNTIME_BUILD_ID,result,io_errors,!bad_checks);
 int bad_errors=checked_file(errors,text,0);
 if(bad_checks||bad_report||bad_errors||io_errors)return 95;
 snprintf(text,sizeof text,"COMPLETE build=%s run=%u result=%d reports_closed=1 checks_closed=1 io_errors=0\n",RUNTIME_BUILD_ID,run,result);
 if(checked_file(temporary,text,1))return 97;
 if(rename(temporary,marker))return 98;
 return result;
}
