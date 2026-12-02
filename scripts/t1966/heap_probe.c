#define _GNU_SOURCE
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <unistd.h>
#include <sys/syscall.h>
#include <sys/uio.h>
#include <fcntl.h>
#include <errno.h>
#include "heap_abi.h"
extern uint8_t *guest;
struct context {const char *route,*op;uint64_t size,align,rsp,caller,owner_caller;unsigned core_calls;};
static __thread struct context ctx;
extern void t1964_task_free(uint64_t);
extern void t1964_task_dump(const char*,int);
static unsigned long long seq;
#include "owners.h"
static uint64_t caller(uint64_t sp){uint64_t q=0;if(!guest||sp>0x100000000ull-8)return 0;struct iovec a={&q,8},b={guest+sp,8};ssize_t n=process_vm_readv(getpid(),&a,1,&b,1,0);if(n<0&&errno==ENOSYS){int fd=open("/proc/self/mem",O_RDONLY);if(fd>=0){n=pread(fd,&q,8,(off_t)(uintptr_t)(guest+sp));close(fd);}}return n==8?q:0;}
static struct context enter(const char *route,const char *op,uint64_t size,uint64_t align,uint64_t sp){int saved=errno;struct context old=ctx;ctx=(struct context){route,op,size,align,sp,caller(sp),0,0};ctx.owner_caller=ctx.caller==0x164a28b?caller(sp+16):ctx.caller;errno=saved;return old;}
struct walk {uint64_t largest,free,live,blocks;int valid;};
static struct walk walk(const LiftHeap *h){struct walk w={0,0,0,0,1};if(h->mem!=guest||h->base>h->top||h->top>h->end||h->end>0x100000000ull){w.valid=0;return w;}uint64_t p=h->base;
 while(p<h->top){if(++w.blocks>4000000||h->top-p<16){w.valid=0;break;}uint64_t v;memcpy(&v,h->mem+p,8);uint64_t n=v&~15ull;if(n<32||n>h->top-p){w.valid=0;break;}if(v&1)w.live+=n-16;else{w.free+=n;if(n>w.largest)w.largest=n;}p+=n;}
 if(w.free!=h->free_bytes||w.live!=h->live_bytes)w.valid=0;return w;}
static void record(const char *core,LiftHeap *h,uint64_t n,uint64_t align,uint64_t ret,uintptr_t host_caller){
 ctx.core_calls++;static __thread unsigned interesting;
 if(ret && n!=446664 && n!=0x25419)return;if(ret&&interesting++>8)return;
 struct walk w=ret?(struct walk){0,0,0,0,-1}:walk(h);
 uint64_t effective=n;if(!strcmp(core,"memalign")&&align>16&&!(align&(align-1)))effective=n>UINT64_MAX-align-32?UINT64_MAX:n+align+32;
 uint64_t need=effective>UINT64_MAX-31?UINT64_MAX:((effective?effective:1)+31)&~15ull;if(need<32)need=32;
 uint64_t tail=h->top<=h->end?h->end-h->top:0;
 const char *reason=ret?"success":!w.valid?"heap_walk_inconsistent":n>h->end-h->base?"request_exceeds_capacity":w.largest>=need?"fitting_free_block_missed":w.free+tail>=need?"fragmentation_no_contiguous_fit":"insufficient_total_free";
 char b[2048];int k=snprintf(b,sizeof b,"T1957_HEAP seq=%llu tid=%ld route=%s op=%s provider=lift_heap_core core=%s n=%llu align=%llu entry_size=%llu entry_align=%llu guest_rsp=0x%llx guest_caller=0x%llx host_caller=0x%llx ret=0x%llx reason=%s base=0x%llx end=0x%llx top=0x%llx tail=%llu live=%llu live_blocks=%llu free=%llu free_blocks=%llu largest_free=%llu walk_valid=%d walk_blocks=%llu n_fail=%llu need=%llu\n",__atomic_add_fetch(&seq,1,__ATOMIC_RELAXED),syscall(SYS_gettid),ctx.route?ctx.route:"internal_or_unwrapped",ctx.op?ctx.op:"unknown",core,(unsigned long long)n,(unsigned long long)align,(unsigned long long)ctx.size,(unsigned long long)ctx.align,(unsigned long long)ctx.rsp,(unsigned long long)ctx.caller,(unsigned long long)host_caller,(unsigned long long)ret,reason,(unsigned long long)h->base,(unsigned long long)h->end,(unsigned long long)h->top,(unsigned long long)tail,(unsigned long long)h->live_bytes,(unsigned long long)h->live_blocks,(unsigned long long)h->free_bytes,(unsigned long long)h->free_blocks,(unsigned long long)w.largest,w.valid,(unsigned long long)w.blocks,(unsigned long long)h->n_fail,(unsigned long long)need);
 if(k>0&&k<(int)sizeof b)write(1,b,k);
}

/* All observers are called by the provider while g_heap_lock is held.
 * Core n_alloc/n_free include calls made internally by realloc/calloc/memalign. */
static uint64_t credits,debits,block_add,block_del,realloc_moves,realloc_same,realloc_failed;
void t1964_emit(const char *phase,const LiftHeap*h){
 int saved=errno;
 owners_emit(phase,h);
 dprintf(1,"T1964_CUT phase=%s alloc=%llu free=%llu bad_free=%llu fail=%llu live=%llu blocks=%llu credit=%llu debit=%llu block_add=%llu block_del=%llu moves=%llu same=%llu realloc_failed=%llu top=%llu capacity=%llu\n",phase,(unsigned long long)h->n_alloc,(unsigned long long)h->n_free,(unsigned long long)h->n_bad_free,(unsigned long long)h->n_fail,(unsigned long long)h->live_bytes,(unsigned long long)h->live_blocks,(unsigned long long)credits,(unsigned long long)debits,(unsigned long long)block_add,(unsigned long long)block_del,(unsigned long long)realloc_moves,(unsigned long long)realloc_same,(unsigned long long)realloc_failed,(unsigned long long)h->top,(unsigned long long)(h->end-h->base));errno=saved;
}
static void balance(LiftHeap*h,uint64_t old,uint64_t now,int had,int has){
 credits+=now;debits+=old;block_add+=has;block_del+=had;
}
extern uint64_t __real_lift_heap_malloc(LiftHeap*,uint64_t);
uint64_t __wrap_lift_heap_malloc(LiftHeap*h,uint64_t n){uint64_t r=__real_lift_heap_malloc(h,n);balance(h,0,r?lift_heap_usable_size(h,r):0,0,!!r);if(r)owners_add(r,lift_heap_usable_size(h,r),n);record("malloc",h,n,16,r,(uintptr_t)__builtin_return_address(0));if(!r)t1964_task_dump("heap_reject",1);if(!r)t1964_emit("reject_malloc",h);return r;}
extern uint64_t __real_lift_heap_memalign(LiftHeap*,uint64_t,uint64_t);
uint64_t __wrap_lift_heap_memalign(LiftHeap*h,uint64_t a,uint64_t n){uint64_t r=__real_lift_heap_memalign(h,a,n);balance(h,0,r?lift_heap_usable_size(h,r):0,0,!!r);if(r)owners_add(r,lift_heap_usable_size(h,r),n);record("memalign",h,n,a,r,(uintptr_t)__builtin_return_address(0));if(!r)t1964_task_dump("heap_reject",1);if(!r)t1964_emit("reject_memalign",h);return r;}
extern uint64_t __real_lift_heap_calloc(LiftHeap*,uint64_t,uint64_t);
uint64_t __wrap_lift_heap_calloc(LiftHeap*h,uint64_t n,uint64_t z){uint64_t r=__real_lift_heap_calloc(h,n,z);balance(h,0,r?lift_heap_usable_size(h,r):0,0,!!r);if(r)owners_add(r,lift_heap_usable_size(h,r),n&&z>UINT64_MAX/n?UINT64_MAX:n*z);record("calloc",h,n&&z>UINT64_MAX/n?UINT64_MAX:n*z,16,r,(uintptr_t)__builtin_return_address(0));if(!r)t1964_task_dump("heap_reject",1);if(!r)t1964_emit("reject_calloc",h);return r;}
extern int __real_lift_heap_free(LiftHeap*,uint64_t);
int __wrap_lift_heap_free(LiftHeap*h,uint64_t p){uint64_t old=lift_heap_usable_size(h,p);int r=__real_lift_heap_free(h,p);if(r&&p){balance(h,old,0,1,0);owners_del(p);t1964_task_free(p);}return r;}
extern uint64_t __real_lift_heap_realloc(LiftHeap*,uint64_t,uint64_t);
uint64_t __wrap_lift_heap_realloc(LiftHeap*h,uint64_t p,uint64_t n){uint64_t old=lift_heap_usable_size(h,p);uint64_t r=__real_lift_heap_realloc(h,p,n);
 if(r){if(p&&old)owners_del(p);owners_add(r,lift_heap_usable_size(h,r),n);uint64_t now=lift_heap_usable_size(h,r);if(p&&old&&r!=p){realloc_moves++;balance(h,old,now,1,1);}else if(p&&old){realloc_same++;if(now>=old)credits+=now-old;else debits+=old-now;}else balance(h,0,now,0,1);}
 else if(!n&&p&&old)balance(h,old,0,1,0);else if(n)realloc_failed++;
 if(n)record("realloc",h,n,16,r,(uintptr_t)__builtin_return_address(0));if(n&&!r)t1964_task_dump("heap_reject_realloc",1);if(n&&!r)t1964_emit("reject_realloc",h);return r;}
extern int __real_lift_heap_dispatch(const char*,const uint64_t*,uint64_t*);
int __wrap_lift_heap_dispatch(const char*name,const uint64_t*a,uint64_t*r){int ms=name&&!strncmp(name,"sceLibcMspace",13);const char*op=ms?name+13:name;if(!op||(!strstr(op,"alloc")&&!strstr(op,"Alloc")&&!strstr(op,"align")&&!strstr(op,"align")))return __real_lift_heap_dispatch(name,a,r);uint64_t x=a[ms?4:5],y=a[ms?3:4];int aligned=op&&(!strcmp(op,"memalign")||!strcmp(op,"Memalign"));uint64_t size=aligned?y:x;if(op&&(!strcmp(op,"realloc")||!strcmp(op,"Realloc")))size=y;if(op&&(!strcmp(op,"calloc")||!strcmp(op,"Calloc")))size=x&&y>UINT64_MAX/x?UINT64_MAX:x*y;struct context old=enter("hle_dispatch",name,size,aligned?x:16,a[7]);int rc=__real_lift_heap_dispatch(name,a,r);ctx=old;return rc;}
#define FAST(kind) \
 extern uint64_t __real_lift_fast_heap_##kind(uint8_t*,uint64_t,uint64_t,uint64_t); \
 uint64_t __wrap_lift_fast_heap_##kind(uint8_t*b,uint64_t a,uint64_t c,uint64_t d){uint64_t sp;__asm__ volatile("mov %0,x26":"=r"(sp));struct context old=enter("fast_" #kind,#kind,!strcmp(#kind,"realloc")?c:!strcmp(#kind,"calloc")?(a&&c>UINT64_MAX/a?UINT64_MAX:a*c):a,16,sp);uint64_t r=__real_lift_fast_heap_##kind(b,a,c,d);ctx=old;return r;}
FAST(malloc)
FAST(calloc)
FAST(realloc)
