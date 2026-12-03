/* Stress-only ring observer. No acquire/release or lock on the observed protocol. */
#define _GNU_SOURCE
#include <stdint.h>
#include <stdatomic.h>
#include <stdio.h>
#include <stdlib.h>
#include <unistd.h>
#include <sys/syscall.h>
static int enabled;
static _Atomic long owner;
static _Atomic uint64_t calls;
static uint64_t rd(const void *arena,unsigned off) {
 uint64_t v;__asm__ volatile("ldr %0, [%1]":"=r"(v):"r"((const char*)arena+off):"memory");return v;
}
__attribute__((constructor)) static void activate(void) {
 const char *s=getenv("ME1_RING_WITNESS");enabled=s&&s[0]=='1'&&s[1]==0;
 fprintf(stderr,"RING_WITNESS active=%d tid=%ld scope=index0 stress_only=1\n",enabled,syscall(SYS_gettid));
}
static void fail(const char *cause,long tid,uint64_t pc,uint64_t w,uint64_t r,uint64_t value) {
 fprintf(stderr,"RING_INVARIANT_FAIL cause=%s tid=%ld owner=%ld PC=0x%lx W=0x%lx R=0x%lx value=0x%lx calls=%lu\n",cause,tid,atomic_load_explicit(&owner,memory_order_relaxed),pc,w,r,value,atomic_load_explicit(&calls,memory_order_relaxed));fflush(stderr);abort();
}
/* event 1: before reservation flag=1; 2: before W store; 3: before flag=0;
 * 4: before actual R ADD; 5: before direct R reset (only bounds). */
void me1_ring_witness(void *arena,uint64_t event,uint64_t pc,uint64_t value,uint64_t descriptor) {
 if(!enabled)return;
 if((event==4||event==5)&&descriptor!=0x27477a8)return;
 long tid=syscall(SYS_gettid);atomic_fetch_add_explicit(&calls,1,memory_order_relaxed);
 uint64_t base=rd(arena,0x2747798),end=rd(arena,0x27477a0);
 uint64_t w=rd(arena,0x27477a8),r=rd(arena,0x27477b8);
 if(!base||end<=base||end-base!=2097152||w<base||w>end||r<base||r>end)fail("cursor_range",tid,pc,w,r,value);
 if(event==1) {
  long old=0;
  if(!atomic_compare_exchange_strong_explicit(&owner,&old,tid,memory_order_relaxed,memory_order_relaxed))fail(old==tid?"producer_reentry":"producer_overlap",tid,pc,w,r,value);
 } else if(event==2) {
  if(atomic_load_explicit(&owner,memory_order_relaxed)!=tid)fail("publication_without_owner",tid,pc,w,r,value);
  uint64_t start=w==end?base:w;
  if(value<=start||value>end|| !(r==w||r<start||r>value))fail("W_sequence_or_live_overlap",tid,pc,w,r,value);
 } else if(event==3) {
  long old=atomic_exchange_explicit(&owner,0,memory_order_relaxed);
  if(old!=tid)fail("release_without_owner",tid,pc,w,r,value);
 } else if(event==4) {
  if(!value||value>end-r||w==r||(r<w&&value>w-r))fail("R_sequence",tid,pc,w,r,value);
 } else if(event==5) {
  if(value!=base||r!=end)fail("R_reset",tid,pc,w,r,value);
 } else fail("unknown_event",tid,pc,w,r,value);
}
