#define _POSIX_C_SOURCE 200809L
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>
#include <errno.h>
#include <sys/stat.h>
#include <time.h>
#include <switch.h>
static const char *mode;
static FILE *test_open(const char*,const char*);
static int test_close(FILE*);
static int test_mkdir(const char*,mode_t);
static int test_flush(FILE*);
static int test_sync(int);
#define T2125_TEST
#define main probe_main
#define fopen test_open
#define fclose test_close
#define mkdir test_mkdir
#define fflush test_flush
#define fsync test_sync
#include "../../probe/sparse/source/main.c"
#undef main
#undef fopen
#undef fclose
#undef mkdir
#undef fflush
#undef fsync
static void block_if(const char *phase){if(!strcmp(mode,phase))for(;;)pause();}
static FILE *test_open(const char*a,const char*b){(void)a;(void)b;block_if("open");return tmpfile();}
static int test_close(FILE*f){block_if("cleanup");return fclose(f);}
static int test_mkdir(const char*a,mode_t b){(void)a;(void)b;block_if("sd");errno=!strcmp(mode,"mount")?EIO:EEXIST;return -1;}
static int test_flush(FILE*f){block_if("flush");return fflush(f);}
static int test_sync(int f){(void)f;block_if("sync");return 0;}
static void *launch(void*a){Thread*t=a;t->entry(t->arg);return NULL;}
Result threadCreate(Thread*t,void(*fn)(void*),void*a,void*b,size_t c,int d,int e){(void)b;(void)c;(void)d;(void)e;t->entry=fn;t->arg=a;return !strcmp(mode,"bootstrap_error");}
Result threadStart(Thread*t){return pthread_create(&t->id,NULL,launch,t);}
void svcSleepThread(int64_t n){struct timespec t={0,n==45000000000LL?100000000:1000000};nanosleep(&t,NULL);}
_Noreturn void svcExitProcess(void){if(pthread_equal(pthread_self(),timer.id)){if(write(2,"WATCHDOG_EXIT\n",14)<0)_exit(125);_exit(124);} _exit(0);}
void svcOutputDebugString(const char*s,size_t n){if(write(2,s,n)<0)_exit(125);}
Result smInitialize(void){block_if("startup");return !strcmp(mode,"init_error");}
void smExit(void){block_if("service_cleanup");}
Result fsdevMountSdmc(void){block_if("mount");return 0;}
void fsdevUnmountDevice(const char*s){(void)s;}
uint64_t armGetSystemTick(void){return 1;}
void *consoleInit(void*p){(void)p;block_if("console");return (void*)1;}
void consoleExit(void*p){(void)p;}
void consoleUpdate(void*p){(void)p;}
int sparse_probe_run(FILE*f){block_if("query");if(!strcmp(mode,"stdio_lock")){flockfile(f);for(;;)pause();}return 0;}
int main(int argc,char**argv){if(argc!=2)return 2;mode=argv[1];return probe_main();}
