#include "probe.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <errno.h>
#include <sys/stat.h>
#include <unistd.h>
#ifdef __SWITCH__
#include <switch.h>
int main() {
    char directory[192];
    // Follow the existing standalone libounce probe: SD is normally pre-mounted.
    if(mkdir("sdmc:/me1",0777) && errno!=EEXIST)fsdevMountSdmc();
    if(mkdir("sdmc:/me1/probes",0777) && errno!=EEXIST)return 2;
    bool made=false;
    for(unsigned i=0;i<100000;i++){
        snprintf(directory,sizeof(directory),"sdmc:/me1/probes/t1111-run-%05u",i);
        if(!mkdir(directory,0777)){made=true;break;}
        if(errno!=EEXIST)return 3;
    }
    if(!made)return 4;
    Result rc=romfsInit();
    if(R_FAILED(rc)){
        char path[256];snprintf(path,sizeof(path),"%s/RESULT-FAIL.txt",directory);
        FILE *f=fopen(path,"w");if(f){fprintf(f,"FAIL romfsInit result=%u\n",rc);fflush(f);fsync(fileno(f));fclose(f);}return 5;
    }
    int result=t1111_probe_run("romfs:/t1111",directory,600);
    char path[256];snprintf(path,sizeof(path),"%s/RESULT-%s.txt",directory,result?"FAIL":"PASS");
    FILE *f=fopen(path,"w");if(f){fprintf(f,"T1111 %s rc=%d independent probe, no game/FPS claim\n",result?"FAIL":"PASS",result);fflush(f);fsync(fileno(f));fclose(f);}
    romfsExit();return result;
}
#else
int main(int argc,char **argv) {
    if(argc<3||argc>4)return 2;
    if(mkdir(argv[2],0777))return 3;
    return t1111_probe_run(argv[1],argv[2],argc==4?strtoul(argv[3],nullptr,10):0);
}
#endif
