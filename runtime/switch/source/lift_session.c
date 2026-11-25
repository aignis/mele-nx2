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
static unsigned session_ending;
/* Per-session budget; reserve 64 KiB for the final batch. Markers are separate. */
enum { AUDIO_LIMIT = 1024 * 1024, AUDIO_FINAL_RESERVE = 64 * 1024 };
static unsigned long audio_bytes;
enum { PROFILE_LIMIT = 256 * 1024, PROFILE_FINAL_RESERVE = 16 * 1024 };
static unsigned long profile_bytes;
static unsigned profile_lock, sample_lock;
static int profile_truncated, profile_io_error, profile_final;
static lift_profile_source profile_source;
static void *profile_context;
static void lock(unsigned *p) { while (__atomic_exchange_n(p, 1, __ATOMIC_ACQUIRE)) {} }
static void unlock(unsigned *p) { __atomic_store_n(p, 0, __ATOMIC_RELEASE); }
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
int lift_session_append_profile(const char *data, unsigned long size, int final) {
    /* Keep room for a single bounded truncation marker in either phase. */
    enum { MARKER_RESERVE = 160 };
    unsigned long limit = (final ? PROFILE_LIMIT : PROFILE_LIMIT - PROFILE_FINAL_RESERVE) - MARKER_RESERVE;
    int ok = 0;
    lock(&profile_lock);
    if (session_active && !session_extra_path[0]) {
        __atomic_store_n(&profile_io_error, 1, __ATOMIC_RELEASE);
    } else if (data && session_active && session_extra_path[0]) {
        if (size <= limit && profile_bytes <= limit - size) {
            int fd = open(session_extra_path, O_WRONLY | O_APPEND);
            if (fd >= 0) {
                profile_bytes += size;
                ok = session_write_all(fd, data, size);
                if (close(fd) != 0) ok = 0;
            }
            if (!ok) __atomic_store_n(&profile_io_error, 1, __ATOMIC_RELEASE);
        } else if (!profile_truncated) {
            char marker[MARKER_RESERVE];
            int n = snprintf(marker, sizeof marker, "build=%s run=%s tick=0 PROFILE_TRUNCATED\n", session_build, session_run);
            profile_truncated = 1;
            if (n > 0 && (size_t)n < sizeof marker && profile_bytes <= PROFILE_LIMIT - (unsigned)n) {
                int fd = open(session_extra_path, O_WRONLY | O_APPEND);
                if (fd >= 0) {
                    profile_bytes += (unsigned)n;
                    int wrote = session_write_all(fd, marker, (size_t)n);
                    if (close(fd) != 0) wrote = 0;
                    if (!wrote) __atomic_store_n(&profile_io_error, 1, __ATOMIC_RELEASE);
                } else __atomic_store_n(&profile_io_error, 1, __ATOMIC_RELEASE);
            } else __atomic_store_n(&profile_io_error, 1, __ATOMIC_RELEASE);
        }
    }
    unlock(&profile_lock);
    return ok;
}
void lift_profile_register(lift_profile_source source, void *context) {
    lock(&sample_lock);
    if (!profile_final) { profile_source = source; profile_context = context; }
    unlock(&sample_lock);
}
int lift_profile_sample(uint64_t tick, int final) {
    char payload[4096], line[4352];
    int ok = 0;
    lock(&sample_lock);
    if (profile_final) { unlock(&sample_lock); return 0; }
    if (final) profile_final = 1;
    if (profile_source && session_active) {
        int n = profile_source(payload, sizeof payload, profile_context);
        if (n >= 0 && (size_t)n < sizeof payload) {
            for (int i = 0; i < n; i++) if (payload[i] == '\r' || payload[i] == '\n' || !payload[i]) payload[i] = ' ';
            payload[n] = 0;
            int len = snprintf(line, sizeof line, "build=%s run=%s tick=%llu %s\n", session_build, session_run, (unsigned long long)tick, payload);
            if (len > 0 && (size_t)len < sizeof line) ok = lift_session_append_profile(line, (unsigned long)len, final);
            else (void)lift_session_append_profile("", PROFILE_LIMIT, final);
        } else if (n >= 0) (void)lift_session_append_profile("", PROFILE_LIMIT, final);
    }
    unlock(&sample_lock);
    return ok;
}
int lift_profile_write_failed(void) { return __atomic_load_n(&profile_io_error, __ATOMIC_ACQUIRE); }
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
void lift_session_end(void) {
    if (__atomic_exchange_n(&session_ending, 1, __ATOMIC_ACQ_REL) || !session_active) return;
    extern void lift_sampler_stop(void) __attribute__((weak));
    if (lift_sampler_stop) lift_sampler_stop();
    extern void lift_profile_final(void) __attribute__((weak));
    if (lift_profile_final) lift_profile_final();
    lock(&sample_lock);
    lock(&profile_lock);
    session_active=0;
    unlock(&profile_lock);
    unlock(&sample_lock);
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
    if(atexit(lift_session_end)!=0) return 0;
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
