#include <stdint.h>
#include <stddef.h>
#include <stdio.h>
#include <assert.h>
#include <sys/mman.h>
#include "lift_videocore_abi.h"
uint8_t *guest;
int lift_vc_active;
static unsigned calls;
static uint64_t last_addr;
static size_t last_size;
uint64_t me1_heap_top(void) { return 0; }
void lift_vc_invalidate_memory(uint64_t addr, size_t size) { ++calls; last_addr=addr; last_size=size; }
extern int lift_heap_dispatch(const char *,const uint64_t *,uint64_t *);
extern uint64_t lift_fast_heap_free(uint8_t *,uint64_t,uint64_t,uint64_t);
static uint64_t call(const char *s,uint64_t p,uint64_t n) { uint64_t args[16]={0},ret=0; args[5]=p; args[4]=n; assert(lift_heap_dispatch(s,args,&ret));return ret; }
int main(void) {
 guest=mmap(0,0xe0000000ULL,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_ANONYMOUS|MAP_NORESERVE,-1,0); assert(guest!=MAP_FAILED);
 uint64_t p=call("malloc",32,0); assert(p); call("free",p,0); assert(calls==0);
 lift_vc_active=1; p=call("malloc",32,0); assert(p); assert(lift_fast_heap_free(guest,p,0,0)==0); assert(calls==1 && last_addr==p && last_size>=32);
 p=call("malloc",32,0); assert(p); call("free",p,0); assert(calls==2 && last_addr==p && last_size>=32);
 p=call("malloc",32,0); assert(p); assert(call("realloc",p,64)); assert(calls>=3 && last_size>0);
 lift_vc_active=0; p=call("malloc",32,0); unsigned old=calls; call("free",p,0); assert(calls==old);
 puts("VC_HEAP_INVALIDATION_PASS");
}
