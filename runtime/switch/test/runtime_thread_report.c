/* Fixture-only reporting. No runtime/scheduler/guest substitutions. */
#include <switch.h>
#include <stdio.h>
#include <stdarg.h>
#include <stdint.h>
#include <string.h>
#include <fcntl.h>
#include <unistd.h>
#include <errno.h>
#include "runtime_thread_report.h"
#ifndef RUNTIME_REPORT_FAULT
#define RUNTIME_REPORT_FAULT 0
#endif
static Mutex report_mutex;
static FILE *report_file; /* Private, never stdout/stderr or thread-local _impure_ptr. */
static unsigned io_errors, ledger_count;
static int report_started;
static uint64_t owner_tid;
typedef struct { unsigned id; int ok; const char *what; } CheckEntry;
static CheckEntry ledger[64];
static int write_locked(const char *data, size_t bytes) {
 if (!report_file) { if (report_started) ++io_errors; return -1; }
 size_t n = RUNTIME_REPORT_FAULT == 3 ? 0 : fwrite(data, 1, bytes, report_file);
 int rc = RUNTIME_REPORT_FAULT == 4 ? EOF : fflush(report_file);
 if (n != bytes || rc || ferror(report_file)) { ++io_errors; return -1; }
 return (int)bytes;
}
static int vprintf_locked(const char *fmt, va_list args) {
 char line[2048];
 int n = vsnprintf(line, sizeof line, fmt, args);
 if (n < 0 || (size_t)n >= sizeof line) { ++io_errors; return -1; }
 return write_locked(line, (size_t)n);
}
int runtime_report_printf(const char *fmt, ...) {
 mutexLock(&report_mutex);
 /* userAppInit precedes report creation; it cannot write to a report not yet opened. */
 if (!report_started) { mutexUnlock(&report_mutex); return 0; }
 va_list args; va_start(args, fmt); int rc = vprintf_locked(fmt, args); va_end(args);
 mutexUnlock(&report_mutex); return rc;
}
/* Also captures calls from separate scheduler/prologue objects and compiler puts folding. */
int __wrap_printf(const char *fmt, ...) {
 mutexLock(&report_mutex);
 if (!report_started) { mutexUnlock(&report_mutex); return 0; }
 va_list args; va_start(args, fmt); int rc = vprintf_locked(fmt, args); va_end(args);
 mutexUnlock(&report_mutex); return rc;
}
int __wrap_puts(const char *s) { return runtime_report_printf("%s\n", s); }
int runtime_report_open(const char *path) {
 mutexLock(&report_mutex); report_started = 1;
 if (R_FAILED(svcGetThreadId(&owner_tid, CUR_THREAD_HANDLE))) ++io_errors;
 report_file = RUNTIME_REPORT_FAULT == 1 ? NULL : fopen(path, "wx");
 if (!report_file) { ++io_errors; mutexUnlock(&report_mutex); return -1; }
 int rc = RUNTIME_REPORT_FAULT == 2 ? -1 : setvbuf(report_file, NULL, _IONBF, 0);
 if (rc) { ++io_errors; if (fclose(report_file)) ++io_errors; report_file = NULL; }
 mutexUnlock(&report_mutex); return rc;
}
int runtime_report_flush(void) {
 mutexLock(&report_mutex);
 int rc = report_file ? fflush(report_file) : EOF;
 if (rc || (report_file && ferror(report_file))) ++io_errors;
 mutexUnlock(&report_mutex); return rc;
}
int runtime_report_close(void) {
 mutexLock(&report_mutex);
 int rc = -1;
 if (report_file) {
  rc = fflush(report_file); if (ferror(report_file)) rc = -1;
  if (fclose(report_file)) rc = -1;
  if (RUNTIME_REPORT_FAULT == 5) rc = -1;
  report_file = NULL;
 }
 if (rc) ++io_errors;
 mutexUnlock(&report_mutex); return rc;
}
unsigned runtime_report_errors(void) {
 mutexLock(&report_mutex); unsigned n = io_errors; mutexUnlock(&report_mutex); return n;
}
void runtime_report_check(unsigned *checks, unsigned *failures, int ok, const char *what) {
 mutexLock(&report_mutex);
 unsigned id = ++*checks; if (!ok) ++*failures;
 /* Independent logical record captured before attempting report IO. */
 if (ledger_count < 64) { ledger[ledger_count].id=id; ledger[ledger_count].ok=ok; ledger[ledger_count++].what=what; }
 else ++io_errors;
 char line[512]; int n=snprintf(line,sizeof line,"CHECK %u %s %s\n",id,ok?"PASS":"FAIL",what);
 if(n<0||(size_t)n>=sizeof line) ++io_errors; else write_locked(line,(size_t)n);
 if (!ok) {
  n=snprintf(line,sizeof line,"RUNTIME_THREAD_FAIL %s\n",what);
  if(n<0||(size_t)n>=sizeof line) ++io_errors; else write_locked(line,(size_t)n);
 }
 mutexUnlock(&report_mutex);
}
static int fd_line(int fd, const char *fmt, ...) {
 char line[1024]; va_list args; va_start(args,fmt); int n=vsnprintf(line,sizeof line,fmt,args); va_end(args);
 if(n<0||(size_t)n>=sizeof line)return -1;
 size_t pos=0;
 while(pos<(size_t)n) {
  ssize_t wrote=RUNTIME_REPORT_FAULT==7?-1:write(fd,line+pos,(size_t)n-pos);
  if(wrote<0&&errno==EINTR&&RUNTIME_REPORT_FAULT!=7)continue;
  if(wrote<=0)return -1;
  pos+=(size_t)wrote;
 }
 return 0;
}
int runtime_checks_write(const char *path, const char *build, const char *mode, int result) {
 uint64_t tid=0;
 if(R_FAILED(svcGetThreadId(&tid,CUR_THREAD_HANDLE))||tid!=owner_tid)return -1;
 CheckEntry entries[64]; unsigned count;
 mutexLock(&report_mutex);count=ledger_count;memcpy(entries,ledger,count*sizeof entries[0]);mutexUnlock(&report_mutex);
 /* Only this UI owner opens/writes/closes checks.log, after runtime_thread joined. */
 int fd=RUNTIME_REPORT_FAULT==6?-1:open(path,O_WRONLY|O_CREAT|O_EXCL,0666);
 if(fd<0)return -1;
 int bad=fd_line(fd,"BUILD %s\nCHECKS_VERSION 1\nMODE %s\nCHECKS_OWNER ui_tid=%llx\n",build,mode,(unsigned long long)tid);
 for(unsigned i=0;i<count;i++)
  if(fd_line(fd,"CHECK %u %s %s\n",entries[i].id,entries[i].ok?"PASS":"FAIL",entries[i].what))bad=-1;
 if(fd_line(fd,"CHECKS_SUMMARY build=%s mode=%s checks=%u result=%d\n",build,mode,count,result))bad=-1;
 if(close(fd))bad=-1;
 if(RUNTIME_REPORT_FAULT==8)bad=-1;
 return bad;
}
