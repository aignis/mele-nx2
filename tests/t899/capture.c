/* T899 harness-only producer; never linked into runtime/NRO. */
#define _GNU_SOURCE
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdatomic.h>
#include <unistd.h>
#include <sys/syscall.h>
#include <sys/uio.h>
#include <fcntl.h>
#include <sys/stat.h>
#include <time.h>
#include <sched.h>
#include <errno.h>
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
static uint64_t bytes,submit_id,flip_id,main_blocks;
static long principal;
static unsigned checkpoints;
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
static int read_guest(uint64_t addr,void *dest,size_t n){
 if(!n)return 1;
 if(!guest||!addr||addr>=ARENA_BYTES||n>ARENA_BYTES-addr)return 0;
 struct iovec dst={dest,n},src={guest+addr,n};
 return process_vm_readv(getpid(),&dst,1,&src,1,0)==(ssize_t)n;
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
 unsigned char *a=malloc(n),*b=malloc(n);int ok=0;
 if(a&&b&&read_guest(addr,a,n)&&read_guest(addr,b,n)&&!memcmp(a,b,n))ok=blob(a,n,out);
 else fail("unreadable_or_unstable");
 free(a);free(b);return ok;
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
   uint64_t addrs[2][16];uint32_t sizes[2][16];
   if(!read_guest(da,addrs[0],num*8)||!read_guest(ds,sizes[0],num*4))fail("dcb_array_unreadable");
   else if((ca==0)!=(cs==0))fail("partial_ccb_arrays");
   else if(ca&&(!read_guest(ca,addrs[1],num*8)||!read_guest(cs,sizes[1],num*4)))fail("ccb_array_unreadable");
   else{
    /* API null CCB arrays mean absent lanes, explicitly zero-length, not a failed read. */
    if(!ca){memset(addrs[1],0,sizeof addrs[1]);memset(sizes[1],0,sizeof sizes[1]);}
    for(unsigned i=0;i<num&&!failed;i++)for(unsigned lane=0;lane<2&&!failed;lane++){
     if(sizes[lane][i]%4){fail("unaligned_pm4");break;}
     if(guest_blob(addrs[lane][i],sizes[lane][i],&bufs[count]))count++;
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
extern uint64_t __real_me1_diag_block(uint64_t);
uint64_t __wrap_me1_diag_block(uint64_t block){
 uint64_t result=__real_me1_diag_block(block);
 if(!enabled||me1_current_slot()!=-1)return result;
 long tid=syscall(SYS_gettid);
 lock();
 if(!failed&&!sealed){
  if(!principal){extern void t886_principal_seen(long);t886_principal_seen(tid);principal=tid;dprintf(1,"T84_ROLE tid=%ld role=guest slot=-1 point=t899_dispatch\n",tid);}
  else if(principal!=tid)fail("principal_tid_changed");
  main_blocks++;
  unsigned boundary=checkpoints==0?30:150;
  if(!failed&&checkpoints<2&&flip_id>boundary)fail("principal_checkpoint_missed");
  if(!failed&&checkpoints<2&&flip_id==boundary){
   dprintf(1,"T886_MAIN_PROGRESS tid=%ld slot=-1 flip=%u blocks=%llu checkpoint=pc_%llx ns=%llu\n",tid,boundary,(unsigned long long)main_blocks,(unsigned long long)block,
     (unsigned long long)({struct timespec t;clock_gettime(CLOCK_MONOTONIC,&t);(uint64_t)t.tv_sec*1000000000+t.tv_nsec;}));
   checkpoints++;
  }
  if(!failed&&flip_id==150&&checkpoints==2&&!pending){
   fprintf(journal,"{\"type\":\"seal\",\"flips\":150,\"checkpoints\":2,\"events\":%u,\"files\":%u,\"bytes\":%llu,\"inputs\":%u}\n",events,files,(unsigned long long)bytes,inputs);
   if(fflush(journal))fail("journal_flush");else{sealed=1;dprintf(1,"T899_CAPTURE_SEALED main_tid=%ld blocks=%llu\n",tid,(unsigned long long)main_blocks);}
  }
 }
 unlock();return result;
}
