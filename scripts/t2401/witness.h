/* Diagnostic only: relaxed atomics on shadow state, never a guest queue lock. */
#ifndef T2401_WITNESS_H
#define T2401_WITNESS_H
#include <stdatomic.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <unistd.h>
#include <sys/syscall.h>
typedef struct { _Atomic long owner; } RingWitness;
static void witness_fail(const char *reason,long tid,long owner,uint64_t w,uint64_t r) {
 fprintf(stderr,"INVARIANT_FAIL reason=%s tid=%ld owner=%ld W=%lu R=%lu\n",reason,tid,owner,w,r);exit(80);
}
static long witness_enter(RingWitness *s,uint64_t w,uint64_t r,uint64_t cap) {
 long tid=syscall(SYS_gettid),old=0;
 if(!atomic_compare_exchange_strong_explicit(&s->owner,&old,tid,memory_order_relaxed,memory_order_relaxed))
  witness_fail(old==tid?"producer_reentry":"producer_overlap",tid,old,w,r);
 if(w>cap||r>cap)witness_fail("cursor_range",tid,tid,w,r);
 return tid;
}
static void witness_publish(RingWitness *s,long tid,uint64_t before,uint64_t after,uint64_t r,uint64_t cap) {
 if(atomic_load_explicit(&s->owner,memory_order_relaxed)!=tid||after>cap||r>cap||after==0|| (before!=cap&&after<=before))
  witness_fail("publication_sequence",tid,atomic_load_explicit(&s->owner,memory_order_relaxed),after,r);
}
static void witness_complete(uint64_t expected,uint64_t actual) {
 if(expected!=actual)witness_fail("return_sequence",syscall(SYS_gettid),0,expected,actual);
}
static void witness_leave(RingWitness *s,long tid) {
 long old=atomic_exchange_explicit(&s->owner,0,memory_order_relaxed);
 if(old!=tid)witness_fail("owner_release",tid,old,0,0);
}
#endif
