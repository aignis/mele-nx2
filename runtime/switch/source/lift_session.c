/* SPDX-License-Identifier: GPL-2.0-or-later */
#include "lift_session.h"
#include <errno.h>
#include <fcntl.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>

static char session_path[256], session_extra_path[256], session_build[33], session_run[33];
static int session_active, session_log_fd = -1;
static int session_write_all(int fd, const char *p, size_t n) {
    while (n) { ssize_t w=write(fd,p,n); if (w<0 && errno==EINTR) continue; if (w<=0) return 0; p+=w; n-=(size_t)w; }
    return 1;
}
static int session_line(const char *kind, int fd) {
    char line[128];
    int n=snprintf(line,sizeof line,"%s build=%s run=%s\n",kind,session_build,session_run);
    return n>0 && (size_t)n<sizeof line && session_write_all(fd,line,(size_t)n);
}
static int session_path_line(const char *path, const char *kind) {
    int fd=open(path,O_WRONLY|O_CREAT|O_APPEND,0666); if(fd<0) return 0;
    int ok=session_line(kind,fd); if(fsync(fd)!=0) ok=0; if(close(fd)!=0) ok=0; return ok;
}
static void session_end(void) {
    if (!session_active) return;
    session_active=0;
    (void)session_path_line(session_path,"RUN_END");
    if(session_extra_path[0]) (void)session_path_line(session_extra_path,"RUN_END");
    if(session_log_fd>=0) { (void)session_line("RUN_END",session_log_fd); (void)fsync(session_log_fd); }
}
int lift_session_start(const char *path,const char *build,uint64_t a,uint64_t b) {
    if(session_active) return 1;
    if(!path || !build || strlen(path)>=sizeof session_path || strlen(build)!=32) return 0;
    for(unsigned i=0;i<32;i++) if(!((build[i]>='0' && build[i]<='9') || (build[i]>='a' && build[i]<='f'))) return 0;
    strcpy(session_path,path); strcpy(session_build,build);
    snprintf(session_run,sizeof session_run,"%016llx%016llx",(unsigned long long)a,(unsigned long long)b);
    if(atexit(session_end)!=0) return 0;
    if(!session_path_line(session_path,"RUN_BEGIN")) return 0;
    session_active=1; return 1;
}
int lift_session_attach_path(const char *path) {
    if(!session_active || !path || strlen(path)>=sizeof session_extra_path || !strcmp(path,session_path)) return 0;
    if(!session_path_line(path,"RUN_BEGIN")) return 0;
    strcpy(session_extra_path,path); return 1;
}
void lift_session_attach_log(int fd) {
    if(!session_active || fd<0) return;
    session_log_fd=fd; (void)session_line("RUN_BEGIN",fd); (void)fsync(fd);
}
