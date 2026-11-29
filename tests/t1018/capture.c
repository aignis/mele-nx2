/* T899 harness-only producer; never linked into runtime/NRO. */
#define _GNU_SOURCE
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdatomic.h>
#include <unistd.h>
#include <sys/syscall.h>
#include "bounded_read.h"
#include <fcntl.h>
#include <sys/stat.h>
#include <time.h>
#include <sched.h>
#include <errno.h>
#include <sys/resource.h>
#define MAX_BUFFER (1024u*1024u)
#define MAX_BYTES (32u*1024u*1024u)
#define MAX_FILES 4096u
#define MAX_EVENTS 8192u
#define ARENA_BYTES (3584ull*1024ull*1024ull)
extern uint8_t *guest;
extern int me1_current_slot(void);
static atomic_flag guard=ATOMIC_FLAG_INIT;
static FILE *journal;
static unsigned enabled,failed,sealed,files,events,pending,inputs;
static uint64_t bytes,submit_id,main_blocks;
static _Atomic uint64_t flip_id;
static long principal;
static unsigned checkpoints;
static unsigned long long lifetime;
static uint64_t nsclock(clockid_t id){struct timespec t;if(clock_gettime(id,&t))return 0;return (uint64_t)t.tv_sec*1000000000+t.tv_nsec;}
static unsigned long long starttime(long tid){
 char p[100],b[4096];snprintf(p,sizeof p,"/proc/self/task/%ld/stat",tid);
 FILE *f=fopen(p,"r");if(!f)return 0;
 if(!fgets(b,sizeof b,f)){fclose(f);return 0;}fclose(f);
 char *v=strrchr(b,')');if(!v)return 0;v+=2;
 for(int field=3;field<22;field++){v=strchr(v,' ');if(!v)return 0;v++;}
 return strtoull(v,0,10);
}
typedef struct { unsigned file,size; } Blob;
static void lock(void){while(atomic_flag_test_and_set_explicit(&guard,memory_order_acquire))sched_yield();}
static void unlock(void){atomic_flag_clear_explicit(&guard,memory_order_release);}
static void fail(const char *why){
 if(!failed){failed=1;dprintf(1,"T899_CAPTURE_REJECT reason=%s\n",why);
  if(journal){fprintf(journal,"{\"type\":\"reject\",\"reason\":\"%s\"}\n",why);fflush(journal);}}
}
__attribute__((constructor)) static void init(void){
 const char *e=getenv("T899_CAPTURE");if(!e||strcmp(e,"1"))return;enabled=1;
 if(mkdir("snapshots",0700)||!(journal=fopen("capture.journal","wx"))){fail("output_exists_or_unwritable");return;}
 setvbuf(journal,0,_IOLBF,0);
 fprintf(journal,"{\"type\":\"config\",\"schema\":\"t899-journal-v1\",\"max_buffer\":%u,\"max_bytes\":%u,\"max_files\":%u,\"max_events\":%u}\n",MAX_BUFFER,MAX_BYTES,MAX_FILES,MAX_EVENTS);
}
/* At most two bounded reads; equal reads are not proof against all guest races. */
static int blob(const void *data,unsigned n,Blob *out){
 if(n>MAX_BUFFER||files>=MAX_FILES||bytes+n>MAX_BYTES){fail("snapshot_limit");return 0;}
 out->file=++files;out->size=n;
 char path[80];snprintf(path,sizeof path,"snapshots/cap-%06u.bin",out->file);
 int fd=open(path,O_WRONLY|O_CREAT|O_EXCL,0600);
 if(fd<0){fail("snapshot_open");return 0;}
 unsigned done=0;while(done<n){ssize_t w=write(fd,(const char*)data+done,n-done);if(w<=0){close(fd);fail("snapshot_write");return 0;}done+=(unsigned)w;}
 if(close(fd)){fail("snapshot_close");return 0;}bytes+=n;return 1;
}
static int guest_blob(uint64_t addr,unsigned n,Blob *out){
 if(n>MAX_BUFFER){fail("buffer_limit");return 0;}
 if(!n)return blob("",0,out);
 unsigned char *a=malloc(n);int ok=0,rc=a?t899_stable(guest,ARENA_BYTES,addr,a,n,0,0):T899_NOMEM;
 if(rc==T899_OK)ok=blob(a,n,out);
 else {dprintf(1,"T899_READ_REJECT addr=%llx size=%u rc=%d\n",(unsigned long long)addr,n,rc);fail("unreadable_or_unstable");}
 free(a);return ok;
}
static void print_blob(Blob b,const char *lane){
 fprintf(journal,"{\"path\":\"snapshots/cap-%06u.bin\",\"size\":%u,\"stable\":true",b.file,b.size);
 if(lane)fprintf(journal,",\"lane\":\"%s\"",lane);fputc('}',journal);
}
static int next_event(void){
 if(++events>MAX_EVENTS){fail("event_limit");return 0;}return 1;
}
extern int __real_me1_gnm_dispatch(const char*,const uint64_t*,uint64_t*);
int __wrap_me1_gnm_dispatch(const char *name,const uint64_t *a,uint64_t *ret){
 int target=!strncmp(name,"sceGnmSubmitCommandBuffers",26)||!strncmp(name,"sceGnmSubmitAndFlipCommandBuffers",33);
 if(!enabled||!target)return __real_me1_gnm_dispatch(name,a,ret);
 Blob bufs[32];unsigned count=0;uint64_t id=0;int recording=0;
 lock();
 if(!failed&&!sealed){
  int wl=strstr(name,"ForWorkload")!=0;
  uint64_t num=wl?a[4]:a[5],da=wl?a[3]:a[4],ds=wl?a[2]:a[3],ca=wl?a[10]:a[2],cs=wl?a[11]:a[10];
  /* Existing submit_locked consumes <=16 pairs; reject rather than hide excess. */
  if(!num||num>16)fail("submit_array_count");
  else{
   T899Arrays arrays;
   int rc=t899_arrays(guest,ARENA_BYTES,num,da,ds,ca,cs,&arrays);
   if(rc!=T899_OK){dprintf(1,"T899_ARRAY_REJECT count=%llu da=%llx ds=%llx ca=%llx cs=%llx rc=%d\n",
    (unsigned long long)num,(unsigned long long)da,(unsigned long long)ds,(unsigned long long)ca,(unsigned long long)cs,rc);fail("submit_array_unreadable");}
   else{
    for(unsigned i=0;i<num&&!failed;i++)for(unsigned lane=0;lane<2&&!failed;lane++){
     if(arrays.size[lane][i]%4){fail("unaligned_pm4");break;}
     if(guest_blob(arrays.address[lane][i],arrays.size[lane][i],&bufs[count]))count++;
    }
    if(!failed){id=++submit_id;pending++;recording=1;}
   }
  }
 }
 unlock();
 int handled=__real_me1_gnm_dispatch(name,a,ret);
 lock();
 if(recording){
  pending--;
  if(!handled)fail("submit_unhandled");
  if(!failed&&next_event()){
   fprintf(journal,"{\"type\":\"event\",\"seq\":%u,\"kind\":\"submit\",\"id\":%llu,\"name\":\"%s\",\"result\":%llu,\"buffers\":[",events,(unsigned long long)id,name,(unsigned long long)*ret);
   for(unsigned i=0;i<count;i++){if(i)fputc(',',journal);print_blob(bufs[i],i%2?"CCB":"DCB");}
   fputs("]}\n",journal);
  }
 }
 unlock();return handled;
}
extern int __real_me1_io_hle(const char*,const uint64_t*,uint8_t*,uint64_t,uint64_t*);
int __wrap_me1_io_hle(const char *name,const uint64_t *a,uint8_t *base,uint64_t size,uint64_t *ret){
 int target=!strcmp(name,"scePadRead")||!strcmp(name,"scePadReadState");
 if(!enabled||!target)return __real_me1_io_hle(name,a,base,size,ret);
 Blob request,response;int recording=0;
 lock();if(!failed&&!sealed){uint64_t args[3]={a[5],a[4],a[3]};
 if(blob(args,sizeof args,&request)){pending++;recording=1;}}unlock();
 int handled=__real_me1_io_hle(name,a,base,size,ret);
 lock();if(recording){
 pending--;inputs++;
 unsigned n=0;
 if(!handled)fail("input_unhandled");
 else if(!strcmp(name,"scePadRead")){if(*ret<=64)n=(unsigned)*ret*128;}
 else if(!*ret)n=128;
 /* On explicit error/no returned states there are no output bytes, never a guessed sample. */
 if(!failed&&guest_blob(a[4],n,&response)&&next_event()){
 fprintf(journal,"{\"type\":\"event\",\"seq\":%u,\"kind\":\"input\",\"name\":\"%s\",\"result\":%llu,\"request\":",events,name,(unsigned long long)*ret);
 print_blob(request,0);fputs(",\"response\":",journal);print_blob(response,0);fputs("}\n",journal);}
 }unlock();return handled;
}
void t899_flip(uint64_t f){
 if(!enabled)return;lock();
 if(!failed&&!sealed){
 if(f!=flip_id+1)fail("flip_gap");else {flip_id=f;if(next_event())fprintf(journal,"{\"type\":\"event\",\"seq\":%u,\"kind\":\"flip\",\"id\":%llu,\"result\":0}\n",events,(unsigned long long)f);}
 }
 unlock();
}
void t1018_begin(void);void t1018_end(void);
void t999_block(uint64_t);
void t999_begin(void);
void t999_end(void);
extern uint64_t __real_me1_diag_block(uint64_t);
uint64_t __wrap_me1_diag_block(uint64_t block){
 uint64_t result=__real_me1_diag_block(block);
 if(!enabled||me1_current_slot()!=-1)return result;
 t999_block(block);
 main_blocks++;
 if(!principal){long first_tid=syscall(SYS_gettid);extern void t886_principal_seen(long);t886_principal_seen(first_tid);principal=first_tid;lifetime=starttime(first_tid);dprintf(1,"T84_ROLE tid=%ld role=guest slot=-1 point=t899_dispatch\n",first_tid);}
 unsigned boundary=checkpoints==0?30:150;
 uint64_t observed=atomic_load_explicit(&flip_id,memory_order_relaxed);
 if(checkpoints>=2 || observed<boundary)return result;
 long tid=syscall(SYS_gettid);
 lock();
 if(!failed&&!sealed){
  if(!principal){extern void t886_principal_seen(long);t886_principal_seen(tid);principal=tid;lifetime=starttime(tid);dprintf(1,"T84_ROLE tid=%ld role=guest slot=-1 point=t899_dispatch\n",tid);}
  else if(principal!=tid)fail("principal_tid_changed");

  if(!failed&&checkpoints<2&&flip_id>boundary)fail("principal_checkpoint_missed");
  if(!failed&&checkpoints<2&&flip_id==boundary){
   uint64_t before=nsclock(CLOCK_MONOTONIC),cpu=nsclock(CLOCK_THREAD_CPUTIME_ID),wall=nsclock(CLOCK_MONOTONIC);
   struct rusage ru={0};int rr=getrusage(RUSAGE_THREAD,&ru);
   uint64_t process=nsclock(CLOCK_PROCESS_CPUTIME_ID),after=nsclock(CLOCK_MONOTONIC);
   dprintf(1,"T976_BOUNDARY tid=%ld pid=%ld lifetime=%llu flip=%u cpu_ns=%llu wall_ns=%llu before_ns=%llu after_ns=%llu process_ns=%llu user_us=%llu kernel_us=%llu rusage_rc=%d host_cpu=%d\n",tid,(long)getpid(),lifetime,boundary,(unsigned long long)cpu,(unsigned long long)wall,(unsigned long long)before,(unsigned long long)after,(unsigned long long)process,(unsigned long long)ru.ru_utime.tv_sec*1000000+ru.ru_utime.tv_usec,(unsigned long long)ru.ru_stime.tv_sec*1000000+ru.ru_stime.tv_usec,rr,sched_getcpu());
   dprintf(1,"T886_MAIN_PROGRESS tid=%ld slot=-1 flip=%u blocks=%llu checkpoint=pc_%llx ns=%llu\n",tid,boundary,(unsigned long long)main_blocks,(unsigned long long)block,
     (unsigned long long)({struct timespec t;clock_gettime(CLOCK_MONOTONIC,&t);(uint64_t)t.tv_sec*1000000000+t.tv_nsec;}));
   extern void t923_boundary(unsigned) __attribute__((weak));
   if(t923_boundary)t923_boundary(boundary);
   if(boundary==30){t999_begin();t1018_begin();}else{t1018_end();t999_end();}
   checkpoints++;
  }
  if(!failed&&flip_id==150&&checkpoints==2&&!pending){
   fprintf(journal,"{\"type\":\"seal\",\"flips\":150,\"checkpoints\":2,\"events\":%u,\"files\":%u,\"bytes\":%llu,\"inputs\":%u}\n",events,files,(unsigned long long)bytes,inputs);
   if(fflush(journal))fail("journal_flush");else{sealed=1;dprintf(1,"T899_CAPTURE_SEALED main_tid=%ld blocks=%llu\n",tid,(unsigned long long)main_blocks);}
  }
 }
 unlock();return result;
}
