#define _GNU_SOURCE
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/mman.h>
#include "lift_guest_arena.h"
#include "lift_guest_store.h"
#include "guest_context.h"
#include "lift_sync.h"
uint8_t *guest;
#ifdef LIFT_GUEST_STORE_CPU_ONLY
#define CPU_ONLY 1
#else
#define CPU_ONLY 0
#endif
static uint64_t address_seen,size_seen;static unsigned acquired,released;static int zero;
extern uint64_t vector_probe(void*),indexed_probe(void*),ldadd_probe(void*),casp_probe(void*);
extern void generated_110912(void*,uint64_t,const void*);
uint64_t lift_vc_memory_write_acquire(uint64_t address,uint64_t bytes){
 if(lift_sync_depth)_Exit(89); /* reservation must fail before entering this provider */
 acquired++;address_seen=address;size_seen=bytes;
 __asm__ volatile("movi v0.16b,#0xee\n movi v18.16b,#0xa5\n msr fpcr,xzr\n msr fpsr,xzr\n msr nzcv,xzr" ::: "v0","v18","cc","memory");return zero?0:7;
}
void lift_vc_memory_write_release(uint64_t token){if(token!=7)abort();released++;__asm__ volatile("movi v0.16b,#0xcc\n movi v18.16b,#0xf5\n msr fpcr,xzr\n msr fpsr,xzr\n msr nzcv,xzr" ::: "v0","v18","cc","memory");}
#define CHECK(x) do{if(!(x)){fprintf(stderr,"FAIL line=%d %s\n",__LINE__,#x);abort();}}while(0)
int main(int argc,char**argv){CHECK(argc==2);guest=mmap(0,LIFT_GUEST_SIZE,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_ANONYMOUS|MAP_NORESERVE,-1,0);CHECK(guest!=MAP_FAILED);
 if(!strcmp(argv[1],"context")){LiftGuestContext*ctx=lift_guest_context_current();uint64_t t=lift_guest_store_acquire((uintptr_t)&ctx->pf,1);CHECK(t==UINT64_MAX&&!acquired);lift_guest_store_release(t);puts("CONTEXT_OWNER_PRIVATE_PASS");return 0;}
 if(!strcmp(argv[1],"held")){LiftMutex lock=LIFT_MUTEX_INITIALIZER(LIFT_LOCK_IO);lift_mutex_lock(&lock);lift_guest_store_acquire((uintptr_t)guest,16);abort();}
 if(!strcmp(argv[1],"unknown")){uint64_t x=0;lift_guest_store_acquire((uintptr_t)&x,8);abort();}
 zero=!strcmp(argv[1],"zero");
 CHECK(vector_probe(guest)==0);CHECK(CPU_ONLY || (acquired==1&&released==1&&address_seen==36&&size_seen==16));
 CHECK(indexed_probe(guest)==0);CHECK(CPU_ONLY || (acquired==2&&released==2&&address_seen==128&&size_seen==8));
 *(uint32_t*)(guest+192)=42;CHECK(ldadd_probe(guest)==0);CHECK(*(uint32_t*)(guest+192)==47&&(CPU_ONLY||size_seen==4));
 *(uint64_t*)(guest+256)=33;*(uint64_t*)(guest+264)=44;CHECK(casp_probe(guest)==0);CHECK(*(uint64_t*)(guest+256)==33&&*(uint64_t*)(guest+264)==44&&(CPU_ONLY||size_seen==16));
 unsigned char pattern[16];for(unsigned i=0;i<16;i++)pattern[i]=0xa0+i;
 generated_110912(guest,0xfa4,pattern);CHECK((CPU_ONLY||(address_seen==0xff8&&size_seen==16))&&!memcmp(guest+0xff8,pattern,16));
 puts("GUEST_STORE_ABI_PASS GPR SIMD NZCV FPCR FPSR SP IP0_IP1_veneer LSE_result indexed_address crossing_full_16");return 0;}
