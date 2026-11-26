#if defined(ME1_HOST_BENCH) && defined(LIFT_LOADING_MEMORY)
/* Host-only diagnostic, included by lift_heap.c with g_heap_lock held.
 * Guest Oodle callback is 0x106390 -> memalign. Its callers occupy the
 * Oodle library [0x40000,0x113000). Log every matched return for offline audit.
 * Stack inspection uses proc mem and bypasses census protections; usable size
 * reads the block header already touched by the serving allocator. */
#include <fcntl.h>
#include <unistd.h>
typedef struct { uint64_t p,n,usable; } LoadingOodleBlock;
static LoadingOodleBlock loading_blocks[16384];
static uint64_t loading_oodle_requested,loading_oodle_usable,loading_oodle_blocks,loading_oodle_overflow;
static LoadingOodleBlock *loading_find(uint64_t p,int insert) {
 unsigned k=(unsigned)((p>>4)*11400714819323198485ull)&16383; LoadingOodleBlock *dead=0;
 for(unsigned i=0;i<16384;i++,k=(k+1)&16383) {
  LoadingOodleBlock *b=&loading_blocks[k];
  if(b->p==p)return b;
  if(b->p==1 && !dead)dead=b;
  if(!b->p)return insert ? (dead ? dead : b) : 0;
 }
 return insert ? dead : 0;
}
static void loading_release(uint64_t p) {
 if(!p)return;
 LoadingOodleBlock *b=loading_find(p,0);if(!b)return;
 loading_oodle_requested-=b->n;loading_oodle_usable-=b->usable;loading_oodle_blocks--;
 printf("LOADING_OODLE_FREE p=%llu n=%llu usable=%llu\n",(unsigned long long)p,(unsigned long long)b->n,(unsigned long long)b->usable);
 b->p=1;
}
static void loading_alloc(uint64_t p,uint64_t n,uint64_t sp) {
 static int fd=-1;uint64_t ret=0;
 if(sp>LIFT_GUEST_SIZE-8)return;
 if(fd<0)fd=open("/proc/self/mem",O_RDONLY|O_CLOEXEC);
 if(fd<0 || pread(fd,&ret,8,(off_t)(uintptr_t)(guest+sp))!=8){loading_oodle_overflow++;return;}
 if(ret<0x40000 || ret>=0x113000)return;
 printf("LOADING_OODLE_ALLOC p=%llu n=%llu ret=%llu\n",(unsigned long long)p,(unsigned long long)n,(unsigned long long)ret);
 if(!p)return;
 LoadingOodleBlock *b=loading_find(p,1);if(!b){loading_oodle_overflow++;return;}
 b->p=p;b->n=n;b->usable=lift_heap_usable_size(&g_heap,p);
 loading_oodle_requested+=n;loading_oodle_usable+=b->usable;loading_oodle_blocks++;
}
#else
#define loading_alloc(p,n,sp) ((void)0)
#define loading_release(p) ((void)0)
#endif
