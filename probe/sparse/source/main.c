/* Standalone composition entry. Link with libounce + OunceVK, not the game. */
#include <switch.h>
#include <stdio.h>
#include <sys/stat.h>
#include <unistd.h>
#include <errno.h>
#include <stdatomic.h>
#include <inttypes.h>
#include "../../../renderer/probe/sparse_probe.c"
static atomic_int finished;
static char timeout_path[200];
static void watchdog(void *unused) {
    (void)unused;
    for(unsigned i=0;i<900;i++){
        if(atomic_load(&finished))return;
        svcSleepThread(50000000);
    }
    FILE *f=fopen(timeout_path,"w");
    if(f){fprintf(f,"status=ERROR reason=watchdog_timeout deadline_seconds=45\n");fflush(f);fsync(fileno(f));fclose(f);}
    svcExitProcess();
}
int main(void) {
    int mounted=0;
    if(R_FAILED(smInitialize()))return 1;
    if(mkdir("sdmc:/me1",0777) && errno!=EEXIST){
        if(R_FAILED(fsdevMountSdmc())){smExit();return 1;}
        mounted=1;
    }
    mkdir("sdmc:/me1",0777);mkdir("sdmc:/me1/probes",0777);
    char path[180];snprintf(path,sizeof(path),"sdmc:/me1/probes/t2124-%" PRIu64 ".log",armGetSystemTick());
    snprintf(timeout_path,sizeof(timeout_path),"%s.timeout",path);
    consoleInit(NULL);
    FILE *log=fopen(path,"wx");
    if(!log){printf("T2124 ERROR SD log: %s\n",path);consoleUpdate(NULL);svcSleepThread(3000000000);consoleExit(NULL);if(mounted)fsdevUnmountDevice("sdmc");smExit();return 1;}
    fprintf(log,"status=STARTING deadline_seconds=45 run=%s\n",path);fflush(log);fsync(fileno(log));
    printf("T2124 sparse capability query; no binds\n%s\n",path);consoleUpdate(NULL);
    Thread timer;
    Result r=threadCreate(&timer,watchdog,NULL,NULL,0x4000,48,-2);
    if(R_SUCCEEDED(r))r=threadStart(&timer);
    if(R_FAILED(r)){fprintf(log,"status=ERROR stage=watchdog result=%u\n",r);fclose(log);consoleExit(NULL);if(mounted)fsdevUnmountDevice("sdmc");smExit();return 1;}
    /* Existing probe releases the console before GPU enumeration. No surface or swapchain. */
    consoleExit(NULL);
    int result=sparse_probe_run(log);
    fclose(log);
    consoleInit(NULL);printf("T2124 %s (code=%d)\n%s\n",result==0?"SUPPORTED query-only":result==2?"UNSUPPORTED":"ERROR",result,path);consoleUpdate(NULL);
    svcSleepThread(3000000000);
    atomic_store(&finished,1);threadWaitForExit(&timer);threadClose(&timer);
    consoleExit(NULL);if(mounted)fsdevUnmountDevice("sdmc");smExit();return result;
}
