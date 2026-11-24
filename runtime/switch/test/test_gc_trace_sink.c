/* Dedicated sink tests: production writer, controlled syscall failures/contended queues. */
#include <assert.h>
#include <stdarg.h>
#include <pthread.h>
#include <stdatomic.h>
#include <sys/stat.h>
#include <time.h>
#include <sched.h>
#include <stdlib.h>
#include <string.h>
#include <errno.h>
#include <fcntl.h>
#include <unistd.h>
static int fault,trace_test_fd=-1,write_stage;
static unsigned sync_calls,trace_closes;
static atomic_int hold_write,write_entered,release_write,final_done,producer_done;
int __real_open(const char*,int,...);ssize_t __real_write(int,const void*,size_t);int __real_fsync(int);int __real_close(int);
int __wrap_open(const char* path,int flags,...){va_list ap;va_start(ap,flags);int mode=va_arg(ap,int);va_end(ap);if(strstr(path,"trace.bin")&&fault==1){errno=EACCES;return -1;}int fd=__real_open(path,flags,mode);if(strstr(path,"trace.bin"))trace_test_fd=fd;return fd;}
ssize_t __wrap_write(int fd,const void *data,size_t size){
 if(fd==trace_test_fd){
  if(atomic_load(&hold_write)){atomic_store(&write_entered,1);while(!atomic_load(&release_write))sched_yield();}
  if(fault==2){errno=EIO;return -1;}
  if(fault==4){if(!write_stage++){errno=EINTR;return -1;}if(size>7)size=7;}
 }return __real_write(fd,data,size);
}
int __wrap_fsync(int fd){if(fd==trace_test_fd){__atomic_fetch_add(&sync_calls,1,__ATOMIC_RELAXED);if(fault==3){errno=EIO;return -1;}}return __real_fsync(fd);}
int __wrap_close(int fd){if(fd==trace_test_fd)__atomic_fetch_add(&trace_closes,1,__ATOMIC_RELAXED);return __real_close(fd);}
#include "../source/lift_session.c"
static int profile(char *out,size_t capacity,void *context){(void)context;static unsigned frame;return snprintf(out,capacity,"PROFILE valid=1 frames=%u",++frame);}
static void *producer(void *arg){uint64_t id=(uint64_t)(uintptr_t)arg;for(unsigned i=0;i<5000;i++)lift_session_trace_emit(1,id,i,NULL,0);return NULL;}
static void *consumer(void *arg){(void)arg;while(!atomic_load(&producer_done)){lift_session_trace_flush(1000,0);sched_yield();}return NULL;}
static void *held_consumer(void *arg){(void)arg;assert(lift_session_trace_flush(1000,0)==1);return NULL;}
static void *final_consumer(void *arg){(void)arg;assert(lift_session_trace_flush(2000,1)==1);atomic_store(&final_done,1);return NULL;}
int main(int argc,char** argv){
 assert(argc==3);int mode=atoi(argv[1]);char path[512],telemetry[512],trace[512];snprintf(path,sizeof path,"%s/session.partial",argv[2]);snprintf(telemetry,sizeof telemetry,"%s/t8-telemetry.log",argv[2]);snprintf(trace,sizeof trace,"%s/trace.bin",argv[2]);
 assert(lift_session_start(path,"0123456789abcdef0123456789abcdef",1,2));assert(lift_session_attach_path(telemetry));lift_profile_register(profile,NULL);
 if(mode==1)fault=1;
 int opened=lift_session_trace_attach(trace,100);
 if(mode==1){assert(!opened);assert(lift_session_trace_emit(1,0,0,NULL,0)==LIFT_TRACE_UNAVAILABLE);lift_session_end();return 0;}
 assert(opened);unsigned initial_syncs=sync_calls;
 if(mode==0||mode==8){
  if(mode==8)fault=4;
  for(uint64_t i=1;i<=3;i++){uint64_t payload[4]={i,0x100000+i*4096,4096,3};assert(lift_session_trace_emit(1,i,i*1000,payload,sizeof payload)==1);assert(sync_calls==initial_syncs+i-1);assert(lift_session_trace_flush(i*1000,0)==1);assert(lift_profile_sample(i*1000,0));}
 }else if(mode==2||mode==3){
  assert(lift_session_trace_emit(1,1,1000,NULL,0)==1);fault=mode;assert(lift_session_trace_flush(1000,0)==LIFT_TRACE_IO);fault=0;LiftTraceStatus s;lift_session_trace_snapshot(&s);assert(s.last_errno==EIO);if(mode==2)assert(s.write_failed==1);else assert(s.written==1&&s.fsync_errors==1);
 }else if(mode==4){
  for(unsigned i=0;i<LIFT_TRACE_QUEUE_RECORDS;i++)assert(lift_session_trace_emit(1,i,i,NULL,0)==1);
  assert(lift_session_trace_emit(1,0,0,NULL,0)==LIFT_TRACE_QUEUE_FULL);
  __atomic_store_n(&trace_queue_lock,1,__ATOMIC_RELEASE);assert(lift_session_trace_emit(1,0,0,NULL,0)==LIFT_TRACE_BUSY);__atomic_store_n(&trace_queue_lock,0,__ATOMIC_RELEASE);
  assert(lift_session_trace_emit(0,0,0,NULL,0)==LIFT_TRACE_INVALID);
 }else if(mode==5){
  unsigned char payload[LIFT_TRACE_MAX_PAYLOAD]={0};int done=0;
  for(unsigned i=0;i<20000;i++){
   int rc=lift_session_trace_emit(1,i,i,payload,sizeof payload);
   if(rc==LIFT_TRACE_QUEUE_FULL){assert(lift_session_trace_flush(i,0)==1);i--;}
   else if(rc==LIFT_TRACE_QUOTA){done=1;break;}else assert(rc==1);
  }assert(done);
 }else if(mode==6){
  pthread_t threads[8],writer;assert(!pthread_create(&writer,NULL,consumer,NULL));for(uintptr_t i=0;i<8;i++)assert(!pthread_create(&threads[i],NULL,producer,(void*)i));for(unsigned i=0;i<8;i++)assert(!pthread_join(threads[i],NULL));atomic_store(&producer_done,1);assert(!pthread_join(writer,NULL));
 }else if(mode==9){
  assert(lift_session_trace_emit(1,1,1000,NULL,0)==1);atomic_store(&hold_write,1);pthread_t writer,final;assert(!pthread_create(&writer,NULL,held_consumer,NULL));while(!atomic_load(&write_entered))sched_yield();
  // Storage is stalled, but the producer still makes progress without I/O.
  assert(lift_session_trace_emit(1,2,2000,NULL,0)==1);assert(lift_session_trace_flush(1500,0)==LIFT_TRACE_BUSY);
  assert(!pthread_create(&final,NULL,final_consumer,NULL));struct timespec delay={0,20000000};nanosleep(&delay,NULL);assert(!atomic_load(&final_done));atomic_store(&release_write,1);assert(!pthread_join(writer,NULL));assert(!pthread_join(final,NULL));assert(atomic_load(&final_done));
 }
 int result=lift_session_trace_flush(4000,1);assert(result==((mode==2||mode==3)?LIFT_TRACE_IO:1));assert(lift_session_trace_flush(5000,1)==result);
 LiftTraceStatus s;lift_session_trace_snapshot(&s);assert(s.final&&s.queued==0&&s.accepted==s.written+s.write_failed);assert(s.attempted==s.accepted+s.dropped_busy+s.dropped_queue+s.dropped_budget+s.dropped_invalid+s.dropped_unavailable);
 assert(trace_closes==1);assert(lift_profile_sample(5000,1));lift_session_end();assert(trace_closes==1);
 struct stat info;assert(!stat(trace,&info));assert((uint64_t)info.st_size<=LIFT_TRACE_SESSION_BYTES);
 printf("TRACE_SINK_PASS mode=%d attempted=%llu accepted=%llu written=%llu failed=%llu bytes=%lld syncs=%u closes=%u\n",mode,(unsigned long long)s.attempted,(unsigned long long)s.accepted,(unsigned long long)s.written,(unsigned long long)s.write_failed,(long long)info.st_size,sync_calls,trace_closes);
}
