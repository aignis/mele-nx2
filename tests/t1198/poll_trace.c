#define _GNU_SOURCE
#include <stdint.h>
#include <stddef.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>
#include <sys/uio.h>
#include <sys/syscall.h>
#include <time.h>
#include <stdatomic.h>
typedef struct { uint64_t id,target,host,obj,vtable,a1,a2,sp; uint32_t before[4],mask,emit; int slot; } PollFrame;
_Static_assert(sizeof(PollFrame)<=192,"bridge frame");
static int enabled;
static _Atomic uint64_t seen,selected,completed,limited,invalid,unresolved,zero_results,nonzero_results,progress_records,filter_read_fail;
extern int me1_current_slot(void);
static uint64_t ns(void){struct timespec t;clock_gettime(CLOCK_MONOTONIC,&t);return (uint64_t)t.tv_sec*1000000000+t.tv_nsec;}
/* Kernel validates readable pages; no unchecked guest host dereference.
 * Captures are independent scalar observations, not an atomic object snapshot. */
static int read_guest(uint64_t off,void *out,size_t n){
 extern unsigned char *guest;
 if(!off||off>(UINT64_C(3584)*1024*1024)||n>(UINT64_C(3584)*1024*1024)-off)return 0;
 struct iovec l={out,n},v={guest+off,n};
 return syscall(SYS_process_vm_readv,getpid(),&l,1,&v,1,0)==(long)n;
}
void poll_summary(void);
static uint32_t fields(uint64_t obj,uint32_t *v){
 static const unsigned offsets[]={0xa8,0xac,0xb4,0xd0}; uint32_t m=0;
 for(unsigned i=0;i<4;i++)if(obj<=UINT64_MAX-offsets[i]&&read_guest(obj+offsets[i],v+i,4))m|=1u<<i;
 return m;
}
static void detail(PollFrame*f,const char*phase){
 unsigned offsets[]={0xa0,0xb0,0xb8,0xd4};uint32_t v[4]={0},m=0;uint64_t d8=0;
 for(unsigned i=0;i<4;i++)if(f->obj<=UINT64_MAX-offsets[i]&&read_guest(f->obj+offsets[i],v+i,4))m|=1u<<i;
 if(f->obj<=UINT64_MAX-0xd8&&read_guest(f->obj+0xd8,&d8,8))m|=16;
 printf("HOST_POLL_DETAIL id=%llu phase=%s mask=%u a0=%u b0=%u b8=%u d4=%u d8=0x%llx\n",(unsigned long long)f->id,phase,m,v[0],v[1],v[2],v[3],(unsigned long long)d8);
}
void poll_enter(PollFrame*f,uint64_t target,uint64_t host,uint64_t obj,uint64_t a1,uint64_t a2,uint64_t vt,uint64_t sp){
 f->id=0;if(!enabled)return; uint64_t ret=0;
 if(!read_guest(sp,&ret,8)){atomic_fetch_add(&filter_read_fail,1);return;}
 if(ret!=0x6da48c)return;
 uint64_t n=atomic_fetch_add(&seen,1)+1;
 f->id=n;f->target=target;f->host=host;f->obj=obj;f->vtable=vt;f->a1=a1;f->a2=a2;f->sp=sp;f->slot=me1_current_slot();f->emit=0;
 if(n>32&&(n&4095))return;
 uint64_t k=atomic_fetch_add(&selected,1)+1;
 if(k>256){atomic_fetch_add(&limited,1);return;}
 if(!host){f->id=0;atomic_fetch_add(&unresolved,1);return;}
 f->emit=1;
 f->id=n;f->target=target;f->host=host;f->obj=obj;f->vtable=vt;f->a1=a1;f->a2=a2;f->sp=sp;f->slot=me1_current_slot();
 memset(f->before,0,sizeof f->before);f->mask=fields(obj,f->before);
 uint64_t actual_vt=0,slot_target=0;int vm=read_guest(obj,&actual_vt,8);int tm=vm&&actual_vt<=UINT64_MAX-0x88&&read_guest(actual_vt+0x88,&slot_target,8);
 if(f->mask!=15||!vm||!tm)atomic_fetch_add(&invalid,1);
 printf("HOST_POLL_ENTER id=%llu ns=%llu slot=%d guest_ret=0x6da48c object=0x%llx vtable_reg=0x%llx vtable_mem=0x%llx vvalid=%d slot_target=0x%llx tvalid=%d target=0x%llx resolved=0x%llx arg0=0x%llx arg1=0x%llx arg2=0x%llx mask=%u a8=%u ac=%u b4=%u d0=%u\n",(unsigned long long)n,(unsigned long long)ns(),f->slot,(unsigned long long)obj,(unsigned long long)vt,(unsigned long long)actual_vt,vm,(unsigned long long)slot_target,tm,(unsigned long long)target,(unsigned long long)host,(unsigned long long)obj,(unsigned long long)a1,(unsigned long long)a2,f->mask,f->before[0],f->before[1],f->before[2],f->before[3]);detail(f,"enter");fflush(stdout);
}
void poll_leave(PollFrame*f,uint64_t eax){
 if(!f->id)return;
 if((uint32_t)eax)atomic_fetch_add(&nonzero_results,1);else atomic_fetch_add(&zero_results,1);
 if(!f->emit){
  if(!(uint32_t)eax||atomic_fetch_add(&progress_records,1)>=32)return;
  uint32_t p[4]={0};unsigned m=fields(f->obj,p);
  printf("HOST_POLL_PROGRESS id=%llu ns=%llu object=0x%llx target=0x%llx eax=0x%x mask=%u a8=%u ac=%u b4=%u d0=%u\n",(unsigned long long)f->id,(unsigned long long)ns(),(unsigned long long)f->obj,(unsigned long long)f->target,(unsigned)eax,m,p[0],p[1],p[2],p[3]);detail(f,"progress");poll_summary();return;
 }
 uint32_t v[4]={0};uint32_t m=fields(f->obj,v);if(m!=15)atomic_fetch_add(&invalid,1);
 printf("HOST_POLL_LEAVE id=%llu ns=%llu slot=%d object=0x%llx target=0x%llx eax=0x%x mask=%u a8=%u ac=%u b4=%u d0=%u\n",(unsigned long long)f->id,(unsigned long long)ns(),f->slot,(unsigned long long)f->obj,(unsigned long long)f->target,(unsigned)eax,m,v[0],v[1],v[2],v[3]);detail(f,"leave");fflush(stdout);atomic_fetch_add(&completed,1);poll_summary();
}
void poll_summary(void){if(enabled)printf("HOST_POLL_SUMMARY seen=%llu selected=%llu completed=%llu limited=%llu invalid=%llu unresolved=%llu cap=256 stride=4096 initial=32 zero=%llu nonzero=%llu progress=%llu filter_read_fail=%llu\n",(unsigned long long)seen,(unsigned long long)selected,(unsigned long long)completed,(unsigned long long)limited,(unsigned long long)invalid,(unsigned long long)unresolved,(unsigned long long)zero_results,(unsigned long long)nonzero_results,(unsigned long long)progress_records,(unsigned long long)filter_read_fail);fflush(stdout);}
extern int __real_main(int,char**);
int __wrap_main(int n,char**v){const char*s=getenv("HOST_POLL_TRACE");enabled=s&&!strcmp(s,"1");atexit(poll_summary);printf("HOST_POLL_CONFIG enabled=%d cap=256 safe_read=process_vm_readv\n",enabled);return __real_main(n,v);}
