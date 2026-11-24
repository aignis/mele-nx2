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
static int telemetry_fd = -1, partial_fd = -1, telemetry_errno;
static int fatal_fd=-1,partial_closed,partial_errno,fatal_errno;
static unsigned partial_lock,fatal_lock;
static unsigned long fatal_bytes;
static uint64_t telemetry_seq, telemetry_tick;
static unsigned error_reports,writer_busy;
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
static int session_line(const char *kind, int fd);
static int partial_open_locked(const char *path) {
    if(partial_closed){errno=EBADF;return 0;}
    if(!path || strlen(path)>=sizeof session_path){errno=EINVAL;return 0;}
    if(partial_fd>=0){if(strcmp(path,session_path)){errno=EINVAL;return 0;}return 1;}
    int fd=open(path,O_WRONLY|O_CREAT|O_APPEND,0666);
    if(fd<0)return 0;
    strcpy(session_path,path);partial_fd=fd;return 1;
}
static void partial_failed(int code){__atomic_store_n(&partial_errno,code?code:EIO,__ATOMIC_RELEASE);}
int lift_session_partial_errno(void){return __atomic_load_n(&partial_errno,__ATOMIC_ACQUIRE);}
int lift_session_fatal_errno(void){return __atomic_load_n(&fatal_errno,__ATOMIC_ACQUIRE);}
static int partial_write_locked(const char *data,size_t size) {
    int ok=partial_fd>=0 && session_write_all(partial_fd,data,size);
    int code=ok?0:(partial_fd<0?EBADF:errno);
    if(ok && fsync(partial_fd)!=0){ok=0;code=errno;}
    if(!ok)partial_failed(code);
    return ok;
}
#include "lift_trace_sink.inc"
int lift_session_partial_mark(const char *path,const char *tag) {
    if(!tag)return 0;
    size_t n=strnlen(tag,65536);if(n>=65536){partial_failed(EFBIG);return 0;}
    lock(&partial_lock);
    int ok=partial_open_locked(path);
    if(ok)ok=session_write_all(partial_fd,tag,n) && session_write_all(partial_fd,"\n",1);
    if(ok && fsync(partial_fd)!=0)ok=0;
    if(!ok)partial_failed(errno);
    unlock(&partial_lock);return ok;
}
int lift_session_append_fatal(const char *data,unsigned long size) {
    lock(&fatal_lock);int ok=0,code=0;
    if(!data || size>4096 || fatal_bytes>16384-size)code=EFBIG;
    else if(fatal_fd<0)code=EBADF;
    else {
        fatal_bytes+=size;ok=session_write_all(fatal_fd,data,size);
        if(!ok)code=errno;
        if(fsync(fatal_fd)!=0){ok=0;code=errno;}
    }
    if(!ok)__atomic_store_n(&fatal_errno,code?code:EIO,__ATOMIC_RELEASE);
    unlock(&fatal_lock);return ok;
}
int lift_session_attach_fatal(const char *path) {
    lock(&fatal_lock);int ok=0;
    if(session_active && path && fatal_fd<0) {
        fatal_fd=open(path,O_WRONLY|O_CREAT|O_APPEND,0666);
        if(fatal_fd>=0){ok=session_line("RUN_BEGIN",fatal_fd);if(fsync(fatal_fd)!=0)ok=0;}
    }
    if(!ok)__atomic_store_n(&fatal_errno,errno?errno:EIO,__ATOMIC_RELEASE);
    unlock(&fatal_lock);return ok;
}
/* Caller owns profile_lock. Errors are sticky and persisted independently of the
 * failed telemetry fd. Failure of this best-effort state write never recurses. */
static void telemetry_error(const char *stage, int code) {
    if (!code) code=EIO;
    __atomic_store_n(&telemetry_errno,code,__ATOMIC_RELEASE);
    __atomic_store_n(&profile_io_error,1,__ATOMIC_RELEASE);
    if(error_reports++>=16)return;
    char line[200];
    int n=snprintf(line,sizeof line,"TELEMETRY_ERROR build=%s run=%s tick=%llu stage=%s errno=%d\n",session_build,session_run,(unsigned long long)__atomic_load_n(&telemetry_tick,__ATOMIC_RELAXED),stage,code);
    if(n>0 && (size_t)n<sizeof line) {
        lock(&partial_lock);(void)partial_write_locked(line,(size_t)n);unlock(&partial_lock);
    }
}
static int telemetry_write(const char *data, size_t size) {
    if(__atomic_exchange_n(&writer_busy,0,__ATOMIC_RELAXED))telemetry_error("writer_busy",EBUSY);
    if(telemetry_fd<0) { telemetry_error("destination",ENOENT); return 0; }
    if(!session_write_all(telemetry_fd,data,size)) {telemetry_error("write",errno);return 0;}
    if(fsync(telemetry_fd)!=0) {telemetry_error("fsync",errno);return 0;}
    return 1;
}
int lift_telemetry_errno(void) {return __atomic_load_n(&telemetry_errno,__ATOMIC_ACQUIRE);}
const char *lift_session_build(void) { return session_active ? session_build : NULL; }
const char *lift_session_run(void) { return session_active ? session_run : NULL; }
int lift_session_append_audio(const char *data, unsigned long size, int final) {
    unsigned long limit = final ? AUDIO_LIMIT : AUDIO_LIMIT - AUDIO_FINAL_RESERVE;
    if(__atomic_exchange_n(&profile_lock,1,__ATOMIC_ACQUIRE)) {
        __atomic_store_n(&writer_busy,1,__ATOMIC_RELAXED);
        __atomic_store_n(&telemetry_errno,EBUSY,__ATOMIC_RELEASE);
        __atomic_store_n(&profile_io_error,1,__ATOMIC_RELEASE);return 0;
    }
    int ok=0;
    if(session_active && data && size<=limit && audio_bytes<=limit-size) {
        audio_bytes+=size; ok=telemetry_write(data,size);
    }
    unlock(&profile_lock); return ok;
}
int lift_session_append_profile(const char *data, unsigned long size, int final) {
    enum { MARKER_RESERVE = 160 };
    unsigned long limit = (final ? PROFILE_LIMIT : PROFILE_LIMIT - PROFILE_FINAL_RESERVE) - MARKER_RESERVE;
    if(__atomic_exchange_n(&profile_lock,1,__ATOMIC_ACQUIRE)) {
        __atomic_store_n(&writer_busy,1,__ATOMIC_RELAXED);
        __atomic_store_n(&telemetry_errno,EBUSY,__ATOMIC_RELEASE);
        __atomic_store_n(&profile_io_error,1,__ATOMIC_RELEASE);return 0;
    }
    int ok=0;
    if(session_active && telemetry_fd<0) telemetry_error("destination",ENOENT);
    else if(session_active && data) {
        if(size<=limit && profile_bytes<=limit-size) {
            profile_bytes+=size; ok=telemetry_write(data,size);
        } else if(!profile_truncated) {
            char marker[MARKER_RESERVE];
            int n=snprintf(marker,sizeof marker,"build=%s run=%s tick=%llu PROFILE_TRUNCATED\n",session_build,session_run,(unsigned long long)__atomic_load_n(&telemetry_tick,__ATOMIC_RELAXED));
            profile_truncated=1;
            if(n>0 && (size_t)n<sizeof marker && profile_bytes<=PROFILE_LIMIT-(unsigned)n) {
                profile_bytes+=(unsigned)n; (void)telemetry_write(marker,(size_t)n);
            }
        }
    }
    unlock(&profile_lock);return ok;
}
void lift_profile_register(lift_profile_source source, void *context) {
    lock(&sample_lock);
    if (!profile_final) { profile_source = source; profile_context = context; }
    unlock(&sample_lock);
}
int lift_profile_sample(uint64_t tick, int final) {
    char payload[12288]={0},line[13568];
    if(__atomic_exchange_n(&sample_lock,1,__ATOMIC_ACQUIRE))return 0;
    if(profile_final || !session_active) {unlock(&sample_lock);return 0;}
    if(final)profile_final=1;
    __atomic_store_n(&telemetry_tick,tick,__ATOMIC_RELAXED);
    uint64_t seq=++telemetry_seq;
    int n=profile_source?profile_source(payload,sizeof payload,profile_context):0;
    int busy=n==LIFT_PROFILE_BUSY;
    int ok=0;
    if(n<0)payload[0]=0;
    if(n>=0 && (size_t)n>=sizeof payload) (void)lift_session_append_profile("",PROFILE_LIMIT,final);
    else {
        for(int i=0;i<n;i++)if(payload[i]=='\r'||payload[i]=='\n'||!payload[i])payload[i]=' ';
        if(n>=0)payload[n]=0;
        LiftTraceStatus trace;lift_session_trace_snapshot(&trace);
        uint64_t trace_dropped=trace.dropped_busy+trace.dropped_queue+trace.dropped_budget+trace.dropped_invalid+trace.dropped_unavailable;
        int len=snprintf(line,sizeof line,"build=%s run=%s tick=%llu SAMPLER seq=%llu errno=%d snapshot_busy=%d snapshot_error=%d final=%d trace_attempted=%llu trace_accepted=%llu trace_written=%llu trace_dropped=%llu trace_write_failed=%llu trace_queued=%llu trace_errno=%llu trace_fsync_errors=%llu %s\n",session_build,session_run,(unsigned long long)tick,(unsigned long long)seq,lift_telemetry_errno(),busy,n<0&&!busy,final,(unsigned long long)trace.attempted,(unsigned long long)trace.accepted,(unsigned long long)trace.written,(unsigned long long)trace_dropped,(unsigned long long)trace.write_failed,(unsigned long long)trace.queued,(unsigned long long)trace.last_errno,(unsigned long long)trace.fsync_errors,payload);
        if(len>0 && (size_t)len<sizeof line)ok=lift_session_append_profile(line,(unsigned long)len,final);
    }
    unlock(&sample_lock);return ok;
}
int lift_profile_write_failed(void) { return __atomic_load_n(&profile_io_error, __ATOMIC_ACQUIRE); }
static int session_write_all(int fd, const char *p, size_t n) {
    while (n) { ssize_t w=write(fd,p,n); if (w<0 && errno==EINTR) continue; if (w<=0) {if(!w)errno=EIO;return 0;} p+=w; n-=(size_t)w; }
    return 1;
}
static int session_line(const char *kind, int fd) {
    char line[128];
    int n=snprintf(line,sizeof line,"%s build=%s run=%s\n",kind,session_build,session_run);
    return n>0 && (size_t)n<sizeof line && session_write_all(fd,line,(size_t)n);
}
void lift_session_end(void) {
    if (__atomic_exchange_n(&session_ending, 1, __ATOMIC_ACQ_REL) || !session_active) return;
    extern void lift_sampler_stop(void) __attribute__((weak));
    if (lift_sampler_stop) lift_sampler_stop();
    extern void lift_profile_final(void) __attribute__((weak));
    if (lift_profile_final) lift_profile_final();
    (void)lift_session_trace_flush(__atomic_load_n(&trace_tick,__ATOMIC_RELAXED),1);
    lock(&sample_lock);
    lock(&profile_lock);
    if(__atomic_exchange_n(&writer_busy,0,__ATOMIC_RELAXED))telemetry_error("writer_busy",EBUSY);
    if(telemetry_fd>=0) {
        if(!session_line("RUN_END",telemetry_fd))telemetry_error("write_end",errno);
        if(fsync(telemetry_fd)!=0)telemetry_error("fsync_end",errno);
        if(close(telemetry_fd)!=0)telemetry_error("close",errno);
        telemetry_fd=-1;
    }
    session_active=0;
    unlock(&profile_lock);
    unlock(&sample_lock);
    lock(&partial_lock);
    int end_ok=partial_fd>=0 && session_line("RUN_END",partial_fd);
    if(!end_ok)partial_failed(partial_fd<0?EBADF:errno);
    if(partial_fd>=0) {
        if(fsync(partial_fd)!=0){partial_failed(errno);end_ok=0;}
        if(close(partial_fd)!=0){partial_failed(errno);end_ok=0;}
        partial_fd=-1;
    }
    partial_closed=1;
    if(!end_ok) {
        char error[180];int n=snprintf(error,sizeof error,"SESSION_ERROR build=%s run=%s tick=%llu stage=partial_end errno=%d\n",session_build,session_run,(unsigned long long)__atomic_load_n(&telemetry_tick,__ATOMIC_RELAXED),lift_session_partial_errno());
        if(n>0&&(size_t)n<sizeof error)(void)lift_session_append_fatal(error,(unsigned long)n);
    }
    unlock(&partial_lock);
    lock(&fatal_lock);
    if(fatal_fd>=0) {
        int ok=session_line("RUN_END",fatal_fd);
        if(fsync(fatal_fd)!=0)ok=0;
        if(close(fatal_fd)!=0)ok=0;
        if(!ok)__atomic_store_n(&fatal_errno,errno?errno:EIO,__ATOMIC_RELEASE);
        fatal_fd=-1;
    }
    unlock(&fatal_lock);
    if(session_log_fd>=0) { (void)session_line("RUN_END",session_log_fd); (void)fsync(session_log_fd); }
}
int lift_session_start(const char *path,const char *build,uint64_t a,uint64_t b) {
    lock(&partial_lock);
    if(session_active){unlock(&partial_lock);return 1;}
    int valid=path && build && strlen(path)<sizeof session_path && strlen(build)==32;
    if(valid)for(unsigned i=0;i<32;i++)if(!((build[i]>='0'&&build[i]<='9')||(build[i]>='a'&&build[i]<='f')))valid=0;
    if(!valid){unlock(&partial_lock);return 0;}
    strcpy(session_build,build);
    snprintf(session_run,sizeof session_run,"%016llx%016llx",(unsigned long long)a,(unsigned long long)b);
    static int registered;
    if(!registered){if(atexit(lift_session_end)!=0){unlock(&partial_lock);return 0;}registered=1;}
    int ok=partial_open_locked(path);
    if(ok)ok=session_line("RUN_BEGIN",partial_fd);
    if(ok && fsync(partial_fd)!=0)ok=0;
    if(!ok)partial_failed(errno);
    if(ok)session_active=1;
    unlock(&partial_lock);return ok;
}
int lift_session_attach_path(const char *path) {
    lock(&profile_lock);
    int ok=0;
    if(telemetry_fd>=0) {unlock(&profile_lock);return 0;}
    if(session_active && path && strlen(path)<sizeof session_extra_path && strcmp(path,session_path)) {
        telemetry_fd=open(path,O_WRONLY|O_CREAT|O_APPEND,0666);
        if(telemetry_fd<0)telemetry_error("open",errno);
        else {
            strcpy(session_extra_path,path);
            ok=session_line("RUN_BEGIN",telemetry_fd);
            if(!ok)telemetry_error("write_begin",errno);
            if(fsync(telemetry_fd)!=0){telemetry_error("fsync_begin",errno);ok=0;}
        }
    } else if(session_active)telemetry_error("attach",EINVAL);
    unlock(&profile_lock);return ok;
}
void lift_session_attach_log(int fd) {
    if(!session_active || fd<0) return;
    session_log_fd=fd; (void)session_line("RUN_BEGIN",fd); (void)fsync(fd);
}

/* Runtime toggle for the frozen clean-only collector. No per-submit file I/O. */
#include "lift_gc_mode.h"
static unsigned gc_mode_once;
static int gc_mode_enabled=1,gc_mode_source,gc_mode_error;
void lift_gc_mode_init(const char *path) {
 unsigned expected=0;if(!__atomic_compare_exchange_n(&gc_mode_once,&expected,1,0,__ATOMIC_ACQ_REL,__ATOMIC_ACQUIRE))return;
 int enabled=1,source=0,error=0;
 if(path) {
  FILE *file=fopen(path,"rb");
  if(!file){source=2;error=errno;}
  else {
   char text[17];size_t n=fread(text,1,sizeof text,file);error=ferror(file)?(errno?errno:EIO):0;
   if(fclose(file)!=0 && !error)error=errno?errno:EIO;
   size_t first=0,last=n;
   while(first<last&&(text[first]==' '||text[first]=='\t'||text[first]=='\r'||text[first]=='\n'))first++;
   while(last>first&&(text[last-1]==' '||text[last-1]=='\t'||text[last-1]=='\r'||text[last-1]=='\n'))last--;
   if(!error && n<sizeof text && last==first+1 && (text[first]=='0'||text[first]=='1')){enabled=text[first]-'0';source=1;}
   else {source=3;if(!error)error=EINVAL;}
  }
 }
 gc_mode_enabled=enabled;gc_mode_source=source;gc_mode_error=error;
 __atomic_store_n(&gc_mode_once,2,__ATOMIC_RELEASE);
}
int lift_gc_preventive_enabled(void) {
 return __atomic_load_n(&gc_mode_once,__ATOMIC_ACQUIRE)==2?gc_mode_enabled:1;
}
void lift_gc_mode_snapshot(LiftGcMode *out) {
 if(!out)return;
 if(__atomic_load_n(&gc_mode_once,__ATOMIC_ACQUIRE)!=2){*out=(LiftGcMode){1,0,0,0};return;}
 *out=(LiftGcMode){gc_mode_enabled,gc_mode_source,gc_mode_error,1};
}
