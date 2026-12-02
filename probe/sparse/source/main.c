/* Standalone query entry. Watchdog starts before any service/SD/stdio call. */
#include <switch.h>
#include <stdio.h>
#include <sys/stat.h>
#include <unistd.h>
#include <errno.h>
#include <inttypes.h>
#ifndef T2125_TEST
#include "../../../renderer/probe/sparse_probe.c"
#else
int sparse_probe_run(FILE *log);
#endif
static Thread timer;
static void watchdog(void *unused) {
    (void)unused;
    svcSleepThread(45000000000LL);
    /* No stdio, filesystem, application lock, service, or cleanup dependency. */
    svcExitProcess();
}
static void debug_error(const char *text) {
    svcOutputDebugString(text, __builtin_strlen(text));
}
int main(void) {
    Result r=threadCreate(&timer,watchdog,NULL,NULL,0x4000,48,-2);
    if(R_SUCCEEDED(r))r=threadStart(&timer);
    if(R_FAILED(r)){debug_error("T2125 ERROR stage=watchdog_bootstrap\n");svcExitProcess();}
    int mounted=0,services=0,screen=0,result=1;
    FILE *log=NULL;
    char path[180];
    r=smInitialize();
    if(R_FAILED(r)){debug_error("T2125 ERROR stage=smInitialize\n");goto done;}
    services=1;
    if(mkdir("sdmc:/me1",0777) && errno!=EEXIST){
        r=fsdevMountSdmc();
        if(R_FAILED(r)){debug_error("T2125 ERROR stage=fsdevMountSdmc\n");goto done;}
        mounted=1;
    }
    if((mkdir("sdmc:/me1",0777)&&errno!=EEXIST) || (mkdir("sdmc:/me1/probes",0777)&&errno!=EEXIST)){
        debug_error("T2125 ERROR stage=mkdir\n");goto done;
    }
    snprintf(path,sizeof(path),"sdmc:/me1/probes/t2125-%" PRIu64 ".log",armGetSystemTick());
    log=fopen(path,"wx");
    if(!log){debug_error("T2125 ERROR stage=SD_log_open\n");goto done;}
    fprintf(log,"status=STARTING deadline_seconds=45 watchdog=active_before_services run=%s\n",path);fflush(log);fsync(fileno(log));
    if(!consoleInit(NULL)){fprintf(log,"status=ERROR stage=consoleInit\n");goto done;}
    screen=1;
    printf("T2125 sparse query; no binds\n%s\n",path);consoleUpdate(NULL);
    consoleExit(NULL);screen=0;
    result=sparse_probe_run(log);
    if(!consoleInit(NULL)){fprintf(log,"status=ERROR stage=console_reinit\n");result=1;goto done;}
    screen=1;
    printf("T2125 %s code=%d\n%s\n",result==0?"SUPPORTED query-only":result==2?"UNSUPPORTED":"ERROR",result,path);consoleUpdate(NULL);
    svcSleepThread(3000000000LL);
 done:
    /* Deadline stays armed across every potentially blocking cleanup operation. */
    if(log){fprintf(log,"wrapper_exit=%d\n",result);fflush(log);fsync(fileno(log));fclose(log);}
    if(screen)consoleExit(NULL);
    if(mounted)fsdevUnmountDevice("sdmc");
    if(services)smExit();
    /* Bypass CRT/stdio exit handlers; timer is never disarmed or joined. */
    svcExitProcess();
}
