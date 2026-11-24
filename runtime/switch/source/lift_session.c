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
/* Per-session budget; reserve 64 KiB for the final batch. Markers are separate. */
enum { AUDIO_LIMIT = 1024 * 1024, AUDIO_FINAL_RESERVE = 64 * 1024 };
static unsigned long audio_bytes;
static int session_write_all(int fd, const char *p, size_t n);
const char *lift_session_build(void) { return session_active ? session_build : NULL; }
const char *lift_session_run(void) { return session_active ? session_run : NULL; }
int lift_session_append_audio(const char *data, unsigned long size, int final) {
    unsigned long limit = final ? AUDIO_LIMIT : AUDIO_LIMIT - AUDIO_FINAL_RESERVE;
    if (!session_active || !session_extra_path[0] || size > limit || audio_bytes > limit - size) return 0;
    int fd = open(session_extra_path, O_WRONLY | O_APPEND);
    if (fd < 0) return 0;
    /* Count attempted bytes even on failure, bounding volume across retries. */
    audio_bytes += size;
    int ok = session_write_all(fd, data, size);
    if (close(fd) != 0) ok = 0;
    return ok;
}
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
    #ifdef ME1_AUDIO
    extern void lift_sampler_stop(void) __attribute__((weak));
    if (lift_sampler_stop) lift_sampler_stop();
    #endif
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
