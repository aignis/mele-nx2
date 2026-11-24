#include "lift_session.h"
#include <fcntl.h>
#include <stdint.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>
int main(int argc,char **argv) {
    if(argc!=6) return 90;
    if(!lift_session_start(argv[1],argv[2],strtoull(argv[3],0,16),strtoull(argv[4],0,16))) return 91;
    if(!lift_session_attach_path("upstream.log")) return 93;
    if(!strcmp(argv[5],"incomplete")) _exit(0);
    if(!strcmp(argv[5],"diagnostic")) {
        int fd=open("diagnostic.log",O_CREAT|O_WRONLY|O_TRUNC|O_APPEND,0666);
        if(fd<0) return 92;
        lift_session_attach_log(fd);
    }
    return 0;
}
