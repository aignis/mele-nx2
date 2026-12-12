#include "lift_capture_exit.h"
#include "capture.h"
/* SPDX-License-Identifier: GPL-2.0-or-later */
#include "lift_session.h"
#include "lift_diag_main_cpu.h"
#include <errno.h>
#include <fcntl.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>
#include <sys/stat.h>
#ifdef __SWITCH__
#include <switch.h>
#endif

static char session_path[512], session_extra_path[512], session_build[33], session_run[33];
static int session_active, session_log_fd = -1;
static char session_dir[384], reserved_partial_path[512];
static int emergency_fd=-1, fatal_fd=-1, partial_fd=-1;
static int telemetry_fd = -1, telemetry_errno;
static uint64_t telemetry_seq, telemetry_tick;
static unsigned error_reports, writer_busy;
static unsigned session_ending;
/* Per-session budget; reserve 64 KiB for the final batch. Markers are separate. */
enum { AUDIO_LIMIT = 1024 * 1024, AUDIO_FINAL_RESERVE = 64 * 1024 };
static unsigned long audio_bytes;
enum { PROFILE_LIMIT = 256 * 1024, PROFILE_FINAL_RESERVE = 16 * 1024 };
static unsigned long profile_bytes;
static unsigned profile_lock, sample_lock;
static uint64_t marked_until;
static unsigned long marked_bytes;
static int marked_done;
/* Independent 1 MiB SAMPLER reserve, inaccessible to general PROFILE. */
void lift_profile_mark(uint64_t tick);

static int profile_truncated, profile_io_error, profile_final;
static lift_profile_source profile_source;
static void *profile_context;
static void lock(unsigned *p) { while (__atomic_exchange_n(p, 1, __ATOMIC_ACQUIRE)) {} }
static void unlock(unsigned *p) { __atomic_store_n(p, 0, __ATOMIC_RELEASE); }
void lift_profile_mark(uint64_t tick){
 int first=0;
 lock(&sample_lock);
 if(!marked_until){marked_until=tick+100000;marked_bytes=0;marked_done=0;first=1;}
 unlock(&sample_lock);
 extern void lift_off_bench_mark(uint64_t) __attribute__((weak));
 extern void lift_pc_sampler_start(void) __attribute__((weak));
 if(first&&lift_off_bench_mark)lift_off_bench_mark(tick);
 if(first){lift_diag_main_cpu_mark_tramo(1);if(lift_pc_sampler_start)lift_pc_sampler_start();}
}
static int session_write_all(int fd, const char *p, size_t n);
static int session_line(const char *kind, int fd);
static void sync_dir(const char *path);
static int raw_record(int fd,const char *data,size_t n){
 if(fd<0)return 0;
 for(unsigned tries=0;n&&tries<32;tries++){
  ssize_t k=write(fd,data,n);if(k<0&&errno==EINTR)continue;
  if(k<=0)return 0;
  data+=k;n-=(size_t)k;
 }
 if(n)return 0;
 for(unsigned tries=0;tries<16;tries++){if(fsync(fd)==0)return 1;if(errno!=EINTR)return 0;}
 return 0;
}
/* Tiny formatter: unlike printf on the ring, this has no shared formatter state. */
typedef struct {char text[768];size_t n;} Emergency;
static void em_text(Emergency *w,const char *s){
 if(!s)s="unknown";
 for(unsigned i=0;s[i]&&i<160&&w->n<sizeof(w->text)-1;i++){
  char c=s[i];w->text[w->n++]=(c=='\n'||c=='\r')?'_':c;
 }
}
static void em_uint(Emergency *w,uint64_t v){char t[20];unsigned n=0;do{t[n++]=(char)('0'+v%10);v/=10;}while(v);while(n&&w->n<sizeof(w->text)-1)w->text[w->n++]=t[--n];}
static void em_int(Emergency*w,int64_t v){if(v<0){em_text(w,"-");em_uint(w,(uint64_t)(-(v+1))+1);}else em_uint(w,(uint64_t)v);}
/* Startup breadcrumbs deliberately bypass session_line, stdio, open wrappers and
 * all logger locks. They work before session_active, and preserve caller errno.
 * The first emergency open is observable through the platform debug sink. */
void lift_session_boot_trace(const char *operation, int64_t result, int error,
                             const char *path) {
    int saved=errno;
    Emergency w={{0},0};
    em_text(&w,"BOOT schema=1 operation=");em_text(&w,operation);
    em_text(&w," result=");em_int(&w,result);
    em_text(&w," errno=");em_int(&w,error);
    em_text(&w," build=");em_text(&w,session_build);
    em_text(&w," run=");em_text(&w,session_run);
    em_text(&w," path=");em_text(&w,path);w.text[w.n++]='\n';
#ifdef __SWITCH__
    extern void lift_boot_debug(const char *, size_t);
    lift_boot_debug(w.text,w.n);
#endif
    (void)raw_record(emergency_fd,w.text,w.n);
    /* A failed write must remain identifiable even if the raw text sink also
     * fails. Directory names need neither formatting nor file writes. They
     * stay inside the already reserved run; never create a shared root log. */
    if(session_dir[0] && (result<0 || error)) {
        Emergency marker={{0},0};em_text(&marker,session_dir);
        em_text(&marker,"/boot-failure-");em_text(&marker,operation);
        em_text(&marker,"-r");em_int(&marker,result);
        em_text(&marker,"-e");em_int(&marker,error);marker.text[marker.n]=0;
        (void)mkdir(marker.text,0777);
    }
    errno=saved;
}
static int boot_observing;
/* Caller owns profile_lock. Errors are sticky and independent of the failed write. */
static void telemetry_report(const char *stage, int code, int profile_error) {
    lift_capture_io_report(stage,code);
    __atomic_store_n(&telemetry_errno, code, __ATOMIC_RELEASE);
    if (profile_error) __atomic_store_n(&profile_io_error, 1, __ATOMIC_RELEASE);
    if (error_reports++ >= 16) return;
    fprintf(stderr, "TELEMETRY_ERROR build=%s run=%s tick=%llu stage=%s errno=%d\n", session_build, session_run,
            (unsigned long long)__atomic_load_n(&telemetry_tick, __ATOMIC_RELAXED), stage, code);
}
static void telemetry_error(const char *stage, int code) { telemetry_report(stage, code, 1); }
static int telemetry_write(const char *data, size_t size) {
#ifdef ME1_DISABLE_SD_LOGS
    (void)data; (void)size; return 1;
#else
    if (__atomic_exchange_n(&writer_busy, 0, __ATOMIC_RELAXED)) telemetry_error("writer_busy", EBUSY);
    if (telemetry_fd < 0) { telemetry_error("destination", ENOENT); return 0; }
    if (!session_write_all(telemetry_fd, data, size)) { telemetry_error("write", errno); return 0; }
    if (fsync(telemetry_fd) != 0) { telemetry_error("fsync", errno); return 0; }
    return 1;
#endif
}
#include "lift_t633_queue.h"
#include "lift_fixed720_decode.h"
#include "lift_guest_arena.h"
#include <time.h>
static uint64_t fixed720_us(void) {struct timespec t;clock_gettime(CLOCK_MONOTONIC,&t);return (uint64_t)t.tv_sec*1000000+t.tv_nsec/1000;}
void lift_fixed720_probe(uint64_t site,const uint64_t *frame) {
 int saved_errno=errno;
 uint64_t thread=0;
#ifdef __SWITCH__
 svcGetThreadId(&thread,CUR_THREAD_HANDLE);
#else
 thread=(uint64_t)__builtin_thread_pointer();
#endif
 fixed720_note(fixed720_decode(site,frame,(const unsigned char *)(uintptr_t)frame[28],LIFT_GUEST_SIZE,fixed720_us(),thread));
 errno=saved_errno;
}
static int t633_sink(const char *data,size_t size) {
 lock(&profile_lock);
 int ok=telemetry_write(data,size);
 unlock(&profile_lock);return ok;
}
void lift_t633_sample(void) {
 unsigned long long lost=__atomic_load_n(&t633_queue.dropped,__ATOMIC_RELAXED);
 static unsigned long long reported;
 fixed720_drain(fixed720_us(),t633_sink);
 lift_t633_drain(t633_sink);
 if(lost!=reported) {char b[128];int n=snprintf(b,sizeof b,"T633 lost_batches=%llu capacity_batches=4 capacity_bytes=131072 session_batches=256 session_bytes=8388608\n",lost);t633_sink(b,(size_t)n);reported=lost;}
}
void lift_session_log_line(const char *line) {
 if(!line)return;
 size_t n=strlen(line); char buf[1024];
 int k=snprintf(buf,sizeof buf,"%s\n",line); if(k<0 || (size_t)k>=sizeof buf || n+1!=(size_t)k)return;
 (void)raw_record(emergency_fd,buf,(size_t)k);
 lock(&profile_lock); if(telemetry_fd>=0)(void)telemetry_write(buf,(size_t)k); unlock(&profile_lock);
}
int lift_telemetry_errno(void) { return __atomic_load_n(&telemetry_errno, __ATOMIC_ACQUIRE); }
const char *lift_session_build(void) { return session_build[0] ? session_build : NULL; }
const char *lift_session_run(void) { return session_run[0] ? session_run : NULL; }
int lift_session_append_audio(const char *data, unsigned long size, int final) {
    unsigned long limit = final ? AUDIO_LIMIT : AUDIO_LIMIT - AUDIO_FINAL_RESERVE;
    if (__atomic_exchange_n(&profile_lock, 1, __ATOMIC_ACQUIRE)) {
        __atomic_store_n(&writer_busy, 1, __ATOMIC_RELAXED);
        __atomic_store_n(&telemetry_errno, EBUSY, __ATOMIC_RELEASE);
        __atomic_store_n(&profile_io_error, 1, __ATOMIC_RELEASE); return 0;
    }
    int ok = 0;
    if (session_active && data && size <= limit && audio_bytes <= limit - size) {
        audio_bytes += size; ok = telemetry_write(data, size);
    }
    unlock(&profile_lock); return ok;
}
static int append_profile_locked(const char *data, unsigned long size, int final) {
    enum { MARKER_RESERVE = 160 };
    unsigned long limit = (final ? PROFILE_LIMIT : PROFILE_LIMIT - PROFILE_FINAL_RESERVE) - MARKER_RESERVE;
    int ok = 0;
    if (session_active && telemetry_fd < 0
#ifdef ME1_DISABLE_SD_LOGS
        && 0
#endif
        ) telemetry_error("destination", ENOENT);
    else if (session_active && data) {
        if (size <= limit && profile_bytes <= limit - size) {
            profile_bytes += size; ok = telemetry_write(data, size);
        } else if (!profile_truncated) {
            char marker[MARKER_RESERVE];
            int n = snprintf(marker, sizeof marker, "build=%s run=%s tick=%llu PROFILE_TRUNCATED\n", session_build, session_run, (unsigned long long)__atomic_load_n(&telemetry_tick, __ATOMIC_RELAXED));
            profile_truncated = 1;
            if (n > 0 && (size_t)n < sizeof marker && profile_bytes <= PROFILE_LIMIT - (unsigned)n) {
                profile_bytes += (unsigned)n; (void)telemetry_write(marker, (size_t)n);
            }
        }
    }
    return ok;
}
int lift_session_append_profile(const char *data, unsigned long size, int final) {
    if (__atomic_exchange_n(&profile_lock, 1, __ATOMIC_ACQUIRE)) {
        __atomic_store_n(&writer_busy, 1, __ATOMIC_RELAXED);
        __atomic_store_n(&telemetry_errno, EBUSY, __ATOMIC_RELEASE);
        __atomic_store_n(&profile_io_error, 1, __ATOMIC_RELEASE); return 0;
    }
    int ok=append_profile_locked(data,size,final);
    unlock(&profile_lock); return ok;
}
#define LIFT_SAMPLER_MARKED 1
#include "lift_sampler_pending.h"
void lift_profile_register(lift_profile_source source, void *context) {
    lock(&sample_lock);
    if (!profile_final) { profile_source = source; profile_context = context; }
    unlock(&sample_lock);
}
__attribute__((weak)) int lift_threads_sample_cpu(char *buf, size_t cap, int final) {
    (void)buf; (void)cap; (void)final; return 0;
}
int lift_profile_sample(uint64_t tick, int final) {
    char payload[4096] = {0}, cpu_buf[512] = {0}, clocks[160] = {0}, vkpc[512] = {0}, gate[1536] = {0}, line[8192];
#ifdef __SWITCH__
    extern void lift_perf_clock_format(char *, size_t) __attribute__((weak)); if(lift_perf_clock_format) lift_perf_clock_format(clocks,sizeof clocks);
#endif
    extern void lift_vkpc_format(char *, size_t) __attribute__((weak));
    if(lift_vkpc_format)lift_vkpc_format(vkpc,sizeof vkpc);
    if (__atomic_exchange_n(&sample_lock, 1, __ATOMIC_ACQUIRE)) return 0;
    if (profile_final || !session_active) { unlock(&sample_lock); return 0; }
    if (final) profile_final = 1;
    __atomic_store_n(&telemetry_tick, tick, __ATOMIC_RELAXED);
    extern void t63_gate_format(char*,size_t) __attribute__((weak));
    if(t63_gate_format)t63_gate_format(gate,sizeof gate);
    extern int lift_vc_present_boundary(uint64_t*) __attribute__((weak));
    uint64_t before=0,after=0; int bv=lift_vc_present_boundary?lift_vc_present_boundary(&before):0;
    extern void lift_profile_presentation_begin(void) __attribute__((weak));
    extern void lift_profile_presentation_end(char*,size_t,int) __attribute__((weak));
    if(lift_profile_presentation_begin)lift_profile_presentation_begin();
    uint64_t seq = ++telemetry_seq;
    int n = profile_source ? profile_source(payload, sizeof payload, profile_context) : 0;
    int av=lift_vc_present_boundary?lift_vc_present_boundary(&after):0;
    char present_bridge[160]; snprintf(present_bridge,sizeof present_bridge," present_bridge_valid=%d present_before=%llu present_after=%llu",bv && av && before==after,(unsigned long long)before,(unsigned long long)after);
    char presentation_cpu[320]={0};
    int ok = 0;
    if (n < 0) payload[0] = 0;
    if (n >= 0 && (size_t)n >= sizeof payload) (void)lift_session_append_profile("", PROFILE_LIMIT, final);
    else {
        for (int i = 0; i < n; i++) if (payload[i] == '\r' || payload[i] == '\n' || !payload[i]) payload[i] = ' ';
        if (n > 0) payload[n] = 0;
        int cn = lift_threads_sample_cpu(cpu_buf, sizeof cpu_buf, final);
        if (cn <= 0 || (size_t)cn >= sizeof cpu_buf) cpu_buf[0] = 0;
        if(lift_profile_presentation_end)lift_profile_presentation_end(presentation_cpu,sizeof presentation_cpu,cpu_buf[0]!=0);
        int len = snprintf(line, sizeof line, "build=%s run=%s tick=%llu SAMPLER seq=%llu errno=%d snapshot_busy=%d snapshot_error=%d final=%d %s%s%s %s%s%s%s%s%s%s\n",
                           session_build, session_run, (unsigned long long)tick, (unsigned long long)seq,
                           lift_telemetry_errno(), 0, n < 0, final, payload,
                           cpu_buf[0] ? " " : "", cpu_buf, clocks, vkpc[0] ? " " : "", vkpc, gate[0] ? " " : "", gate, present_bridge, presentation_cpu);
        if (len > 0 && (size_t)len < sizeof line) {
            ok = sampler_submit(line, (unsigned long)len, final);
        }
    }
    unlock(&sample_lock); return ok;
}
int lift_profile_write_failed(void) { return __atomic_load_n(&profile_io_error, __ATOMIC_ACQUIRE); }
static int session_write_all(int fd, const char *p, size_t n) {
    while (n) { ssize_t w=write(fd,p,n); if(boot_observing)lift_session_boot_trace("begin.write",w,w<0?errno:0,NULL); if (w<0 && errno==EINTR) continue; if (w<=0) { if(!w) errno=EIO; return 0; } p+=w; n-=(size_t)w; }
    return 1;
}
static int session_line(const char *kind, int fd) {
    char line[128];
    int n=snprintf(line,sizeof line,"%s build=%s run=%s\n",kind,session_build,session_run);
    if(boot_observing)lift_session_boot_trace("begin.format",n,n<0?errno:0,NULL);
    return n>0 && (size_t)n<sizeof line && session_write_all(fd,line,(size_t)n);
}
static int session_path_line(const char *path, const char *kind) {
#ifdef ME1_DISABLE_SD_LOGS
    (void)path; (void)kind; return 1;
#else
    /* Diagnostic15 on Horizon rejected the second writable open while the
     * reserved fd was live. RUN_BEGIN and RUN_END belong to that fd; retain
     * it for subsequent marks instead of reopening (or closing) the file. */
    if(partial_fd>=0 && !strcmp(path,reserved_partial_path)) {
        if(boot_observing)lift_session_boot_trace("begin.reuse",partial_fd,0,path);
        int ok=session_line(kind,partial_fd);
        int first=ok?0:errno;
        int rc=fsync(partial_fd);
        int error=rc?errno:0;if(rc && ok)first=error;
        if(boot_observing)lift_session_boot_trace("begin.fsync",rc,error,path);
        if(!ok || rc)errno=first;
        return ok && rc==0;
    }
    if(boot_observing)lift_session_boot_trace("begin.open.enter",0,0,path);
    int fd=open(path,O_WRONLY|O_CREAT|O_APPEND,0666);
    if(boot_observing)lift_session_boot_trace("begin.open",fd,fd<0?errno:0,path);
    if(fd<0) return 0;
    int ok=session_line(kind,fd), first=ok?0:errno;
    int rc=fsync(fd), error=rc?errno:0;
    if(boot_observing)lift_session_boot_trace("begin.fsync",rc,error,path);
    if(rc){if(ok)first=error;ok=0;}
    rc=close(fd);error=rc?errno:0;
    if(boot_observing)lift_session_boot_trace("begin.close",rc,error,path);
    if(rc){if(ok)first=error;ok=0;}
    if(!ok)errno=first;
    return ok;
#endif
}
void lift_session_end(void) {
    extern void lift_crash_mark_clean_exit(void) __attribute__((weak));
    if (lift_crash_mark_clean_exit) lift_crash_mark_clean_exit();
    pf_switch_stop();
    if (__atomic_exchange_n(&session_ending, 1, __ATOMIC_ACQ_REL) || !session_active) return;
    extern void lift_sampler_stop(void) __attribute__((weak));
    if (lift_sampler_stop) lift_sampler_stop();
    extern void lift_pc_sampler_stop(void) __attribute__((weak));
    if (lift_pc_sampler_stop) lift_pc_sampler_stop();
    extern void lift_profile_final(void) __attribute__((weak));
    if (lift_profile_final) lift_profile_final();
#if LIFT_DIAG_MAIN_CPU
    {
        char diag_path[512];
        if (lift_session_path(diag_path, sizeof diag_path, "diag-main-cpu.json")) {
            (void)lift_diag_main_cpu_dump(diag_path, lift_session_log_line);
        }
        if (lift_session_path(diag_path, sizeof diag_path, "diag-t21-cpu.json")) {
            (void)lift_diag_t21_cpu_dump(diag_path, lift_session_log_line);
        }
    }
#endif
    lock(&sample_lock);
    lock(&profile_lock);
    (void)sampler_flush_locked();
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
    if(lift_capture_exit_active()) {
        /* An SD failure must not trigger a fallback open during auto-exit. */
        if(partial_fd>=0) {
            if(!session_line("RUN_END",partial_fd))lift_capture_io_report("session_RUN_END",errno);
            if(fsync(partial_fd))lift_capture_io_report("session_RUN_END_sync",errno);
        } else lift_capture_io_report("session_RUN_END_missing",ENOENT);
    } else if(!session_path_line(session_path,"RUN_END"))lift_capture_io_report("session_RUN_END",errno);
    if(session_log_fd>=0) { if(!session_line("RUN_END",session_log_fd))lift_capture_io_report("log_RUN_END",errno); if(fsync(session_log_fd))lift_capture_io_report("log_sync_end",errno); }
}
int lift_session_start(const char *path,const char *build,uint64_t a,uint64_t b) {
    lift_session_boot_trace("start.enter",session_active,0,path);
    if(session_active) return 1;
    if(lift_capture_exit_active()&&!lift_capture_exit_closed()){errno=EBUSY;return 0;}
    if(!path || !build || strlen(path)>=sizeof session_path || strlen(build)!=32) return 0;
    for(unsigned i=0;i<32;i++) if(!((build[i]>='0' && build[i]<='9') || (build[i]>='a' && build[i]<='f'))) return 0;
    strcpy(session_path,path); strcpy(session_build,build);
    lift_diag_main_cpu_session_reset();
    int run_length=snprintf(session_run,sizeof session_run,"%016llx%016llx",(unsigned long long)a,(unsigned long long)b);
    lift_session_boot_trace("start.run.format",run_length,run_length<0?errno:0,path);
    lift_session_boot_trace("start.identity",1,0,session_path);
    lift_session_boot_trace("start.atexit.enter",0,0,session_path);
    errno=0; /* atexit does not promise an errno value on failure. */
    int rc=atexit(lift_session_end);
    lift_session_boot_trace("start.atexit",rc,rc?errno:0,session_path);
    if(rc) return 0;
    {
        extern void lift_crash_install_atexit(void) __attribute__((weak));
        if (lift_crash_install_atexit) lift_crash_install_atexit();
    }
    boot_observing=1;
    int ok=session_path_line(session_path,"RUN_BEGIN");
    boot_observing=0;
    lift_session_boot_trace("start.RUN_BEGIN",ok,ok?0:errno,session_path);
    if(!ok) return 0;
    session_active=1; return 1;
}
int lift_session_attach_path(const char *path) {
#ifdef ME1_DISABLE_SD_LOGS
    (void)path; return 1;
#else
    char resolved[512];
    if(!lift_session_path(resolved,sizeof resolved,path))return 0;
    path=resolved;
    lock(&profile_lock);
    int ok=0;
    if(telemetry_fd>=0) {unlock(&profile_lock);return 0;}
    if(session_active && path && strlen(path)<sizeof session_extra_path && strcmp(path,session_path)) {
        telemetry_fd=open(path,O_WRONLY|O_CREAT|O_APPEND,0666);
        if(telemetry_fd<0)telemetry_report("open",errno,0);
        else {
            strcpy(session_extra_path,path);
            ok=session_line("RUN_BEGIN",telemetry_fd);
            if(!ok)telemetry_report("write_begin",errno,0);
            if(fsync(telemetry_fd)!=0){telemetry_report("fsync_begin",errno,0);ok=0;}
        }
    } else if(session_active)telemetry_report("attach",EINVAL,0);
    unlock(&profile_lock); if(ok && session_dir[0])sync_dir(session_dir); return ok;
#endif
}
void lift_session_attach_log(int fd) {
    if(!session_active || fd<0) return;
    session_log_fd=fd; (void)session_line("RUN_BEGIN",fd); (void)fsync(fd);
}

static void sync_dir(const char *path) {
 int saved=errno, first=0, failed=0;
 int fd=open(path,O_RDONLY);
 if(fd<0){failed=1;first=errno;lift_session_boot_trace("dir.open",fd,first,path);}
 else {
  int rc=fsync(fd), error=rc?errno:0;
  if(rc){failed=1;first=error;}
  lift_session_boot_trace("dir.fsync",rc,error,path);
  rc=close(fd);error=rc?errno:0;
  if(rc){if(!failed)first=error;failed=1;lift_session_boot_trace("dir.close",rc,error,path);}
 }
#ifdef __SWITCH__
 Result commit=fsdevCommitDevice("sdmc");
 if(R_FAILED(commit))lift_session_boot_trace("dir.commit",(int64_t)commit,0,path);
#endif
 errno=failed?first:saved;
}
/* Only this startup path creates directories. mkdir is the collision test and
 * reservation in one operation; stat-before-create would allow two starters. */
static int directory(const char *path) {
 if(mkdir(path,0777)==0){
  char parent[384]; size_t len=strlen(path);
  if(len<sizeof parent){memcpy(parent,path,len+1); char *slash=strrchr(parent,'/'); if(slash && slash!=parent){*slash=0;sync_dir(parent);}}
  sync_dir(path);
  return 1;
 }
 if(errno!=EEXIST)return 0;
 struct stat st;return stat(path,&st)==0 && S_ISDIR(st.st_mode);
}
static int parents(const char *path) {
 char tmp[384];size_t n=strlen(path);if(n>=sizeof tmp){errno=ENAMETOOLONG;return 0;}
 memcpy(tmp,path,n+1);char *start=strchr(tmp,':');start=start?start+2:tmp+(*tmp=='/');
 for(char *p=start;*p;p++)if(*p=='/'){*p=0;if(!directory(tmp))return 0;*p='/';}
 return directory(tmp);
}
const char *lift_session_directory(void){return session_dir[0]?session_dir:NULL;}
int lift_session_path(char *out,size_t capacity,const char *path){
 if(!out||!capacity||!path){errno=EINVAL;return 0;}
 if(!session_dir[0]) {
#ifdef __SWITCH__
  errno=ENOTCONN;return 0;
#endif
  size_t n=strlen(path);if(n>=capacity){errno=ENAMETOOLONG;return 0;}memcpy(out,path,n+1);return 1;}
 const char *name=strrchr(path,'/');name=name?name+1:path;
 if(!*name||!strcmp(name,".")||!strcmp(name,"..")){errno=EINVAL;return 0;}
 int n=snprintf(out,capacity,"%s/%s",session_dir,name);
 if(n<0||(size_t)n>=capacity){errno=ENAMETOOLONG;return 0;}return 1;
}
int lift_session_emergency_fd(void){return emergency_fd;}
int lift_session_fatal_write(const char *data,unsigned long size){pf_switch_failure();/* Fatal batches use the preopened emergency descriptor if the primary sink
 * fails (including short writes or fsync). Never retry forever or open a file. */
 if(!data || size>65536)return 0;
 if(raw_record(fatal_fd,data,(size_t)size))return 1;
 return raw_record(emergency_fd,data,(size_t)size);}
int lift_session_failure(const char*phase,const char*operation,int64_t result,uint64_t size,int32_t memory_type,uint32_t bits){pf_switch_failure();
 Emergency w={{0},0};em_text(&w,"FAILURE schema=1 build=");em_text(&w,session_build);em_text(&w," run=");em_text(&w,session_run);
 em_text(&w," phase=");em_text(&w,phase);em_text(&w," operation=");em_text(&w,operation);em_text(&w," result_available=");em_uint(&w,result!=INT64_MIN);em_text(&w," result=");em_int(&w,result);
 em_text(&w," size=");em_uint(&w,size);em_text(&w," memory_type=");em_int(&w,memory_type);em_text(&w," memory_type_bits=");em_uint(&w,bits);w.text[w.n++]='\n';
 int ok=raw_record(emergency_fd,w.text,w.n);(void)raw_record(fatal_fd,w.text,w.n);return ok;
}
int lift_session_buffer_failure(const char *phase,const LiftBufferAllocationFailure *r){pf_switch_failure();
 if(!r)return 0;
 Emergency w={{0},0};
 em_text(&w,"FAILURE schema=2 build=");em_text(&w,session_build);
 em_text(&w," run=");em_text(&w,session_run);
 em_text(&w," phase=");em_text(&w,phase);
 em_text(&w," operation=vmaCreateBuffer result_available=1 result=");em_int(&w,r->result);
 em_text(&w," size=");em_uint(&w,r->size);
 em_text(&w," buffer_usage=");em_uint(&w,r->buffer_usage);
 em_text(&w," buffer_flags=");em_uint(&w,r->buffer_flags);
 em_text(&w," memory_usage=");em_uint(&w,r->memory_usage);
 em_text(&w," allocation_flags=");em_uint(&w,r->allocation_flags);
 em_text(&w," required_flags=");em_uint(&w,r->required_flags);
 em_text(&w," preferred_flags=");em_uint(&w,r->preferred_flags);
 em_text(&w," requested_memory_type_bits=");em_uint(&w,r->requested_memory_type_bits);
 em_text(&w," pool_present=");em_uint(&w,r->pool_present);
 em_text(&w," memory_type=-1 memory_requirements_available=0");w.text[w.n++]='\n';
 int ok=raw_record(emergency_fd,w.text,w.n);
 (void)raw_record(fatal_fd,w.text,w.n);return ok;
}
int lift_session_phase(const char*phase,const char*operation){
 Emergency w={{0},0};em_text(&w,"PHASE build=");em_text(&w,session_build);em_text(&w," run=");em_text(&w,session_run);em_text(&w," phase=");em_text(&w,phase);em_text(&w," operation=");em_text(&w,operation);w.text[w.n++]='\n';return raw_record(emergency_fd,w.text,w.n);
}
int lift_session_mark(const char*tag){
 if(!tag||partial_fd<0)return 0;
 size_t n=0;while(n<65536&&tag[n])++n;if(n==65536){errno=EMSGSIZE;return 0;}
 /* Incident snapshots are multiline and may exceed the emergency formatter's
  * bounded fields. Preserve the complete payload without heap/stdio or locks. */
 Emergency w={{0},0};em_text(&w,"build=");em_text(&w,session_build);em_text(&w," run=");em_text(&w,session_run);em_text(&w," phase=");
 return raw_record(partial_fd,w.text,w.n)&&raw_record(partial_fd,tag,n)&&raw_record(partial_fd,"\n",1);
}

int lift_session_reserve(const char *root,const char *build,uint64_t a,uint64_t b){
 lift_session_boot_trace("reserve.enter",session_active,0,root);
 if(session_active)return 1;
 if(lift_capture_exit_active()&&!lift_capture_exit_closed()){errno=EBUSY;return 0;}
 if(!root||!build||strlen(build)!=32){errno=EINVAL;return 0;}
 for(unsigned i=0;i<32;i++)if(!((build[i]>='0'&&build[i]<='9')||(build[i]>='a'&&build[i]<='f'))){errno=EINVAL;return 0;}
 char parent[320];int n=snprintf(parent,sizeof parent,"%s/%s",root,build);
 if(n<0||(size_t)n>=sizeof parent){errno=ENAMETOOLONG;return 0;}
 if(!parents(parent))return 0;
 for(unsigned attempt=0;attempt<65536;attempt++){
  n=snprintf(session_dir,sizeof session_dir,"%s/%016llx%016llx",parent,(unsigned long long)a,(unsigned long long)b);
  if(n<0||(size_t)n>=sizeof session_dir){session_dir[0]=0;errno=ENAMETOOLONG;return 0;}
  if(mkdir(session_dir,0777)==0){
   sync_dir(parent); sync_dir(session_dir);
   break;
  }
  if(errno!=EEXIST||attempt==65535){session_dir[0]=0;return 0;}
  if(++b==0)++a;
 }
 char path[512];
 #ifndef ME1_DISABLE_SD_LOGS
 if(!lift_session_path(path,sizeof path,"emergency.log"))goto fail;
 lift_session_boot_trace("reserve.emergency.enter",0,0,path);
 emergency_fd=open(path,O_WRONLY|O_CREAT|O_EXCL|O_APPEND,0666);
 lift_session_boot_trace("reserve.emergency",emergency_fd,emergency_fd<0?errno:0,path);if(emergency_fd<0)goto fail;
 #endif
 if(!lift_session_path(path,sizeof path,"t8-fatal.log"))goto fail;
 lift_session_boot_trace("reserve.fatal.enter",0,0,path);
 fatal_fd=open(path,O_WRONLY|O_CREAT|O_EXCL|O_APPEND,0666);
 lift_session_boot_trace("reserve.fatal",fatal_fd,fatal_fd<0?errno:0,path);if(fatal_fd<0)goto fail;
 #ifndef ME1_DISABLE_SD_LOGS
 if(!lift_session_path(path,sizeof path,"session.partial"))goto fail;
 lift_session_boot_trace("reserve.partial.enter",0,0,path);
 partial_fd=open(path,O_WRONLY|O_CREAT|O_EXCL|O_APPEND,0666);
 lift_session_boot_trace("reserve.partial",partial_fd,partial_fd<0?errno:0,path);if(partial_fd<0)goto fail;
 strcpy(reserved_partial_path,path);
 #endif
 lift_session_boot_trace("reserve.start.enter",0,0,path);
 if(!lift_session_start(path,build,a,b))goto fail;
 #ifndef ME1_DISABLE_SD_LOGS
 if(!session_line("RUN_BEGIN",emergency_fd)||fsync(emergency_fd))goto fail;
 #endif
 if(!session_line("RUN_BEGIN",fatal_fd)||fsync(fatal_fd))goto fail;
 sync_dir(session_dir);
 (void)lift_session_mark("session_reserved");lift_session_boot_trace("reserve.complete",1,0,path);return 1;
fail:
 {int saved=errno;lift_session_boot_trace("reserve.fail",0,saved,path);if(emergency_fd>=0)close(emergency_fd);if(fatal_fd>=0)close(fatal_fd);if(partial_fd>=0)close(partial_fd);emergency_fd=fatal_fd=partial_fd=-1;session_active=0;session_dir[0]=0;reserved_partial_path[0]=0;errno=saved;return 0;}
}

/* Dedicated binary stream through existing durable raw_record writer, no
 * profile budget and no ring mutex. Open before guest; only writer task writes.
 * Retain .partial and all committed blocks on fatal, short write or fsync error. */
static int pf_fd=-1;
static char pf_partial[512],pf_complete[512];
int lift_pf_open(void){
 if(!lift_session_path(pf_partial,sizeof pf_partial,"guest-functions.partial") ||
    !lift_session_path(pf_complete,sizeof pf_complete,"guest-functions.bin"))return 0;
 pf_fd=open(pf_partial,O_CREAT|O_EXCL|O_WRONLY,0666);
 if(pf_fd<0){lift_session_boot_trace("profiler.open",-1,errno,pf_partial);return 0;}
 sync_dir(pf_partial);return 1;
}
int lift_pf_write(const void*data,size_t n,void*ctx){
 (void)ctx;int ok=raw_record(pf_fd,data,n);
 if(!ok)lift_session_boot_trace("profiler.write",-1,errno,pf_partial);
 return ok;
}
void lift_pf_close(int complete){
 int ok=1, first=0;
 if(pf_fd>=0){
  if(fsync(pf_fd)){first=errno;ok=0;}
  if(close(pf_fd)){if(ok)first=errno;ok=0;}pf_fd=-1;
 }
 if(complete&&ok){if(rename(pf_partial,pf_complete)){first=errno;ok=0;}else sync_dir(pf_complete);}
 if(!complete||!ok)lift_session_boot_trace("profiler.partial",-1,ok?0:first,pf_partial);
 if(!ok)errno=first;
}

/* After final log flush: all aliases are invalidated before closing. */
void lift_session_detach_log(int fd){if(session_log_fd==fd)session_log_fd=-1;}
void lift_session_close_files(void){
 int *owned[]={&telemetry_fd,&partial_fd,&fatal_fd,&emergency_fd};
 const char *names[]={"telemetry_final_close","session_partial_close","session_fatal_close","session_emergency_close"};
 for(unsigned i=0;i<4;i++){int fd=*owned[i];*owned[i]=-1;lift_capture_fd_close(fd,names[i]);}
 /* The ring owns session_log_fd and closes it through lift_log_close. */
 session_log_fd=-1;
}
