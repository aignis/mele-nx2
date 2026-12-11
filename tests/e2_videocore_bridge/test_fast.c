#include <stdint.h>
#include <stddef.h>
#include <stdio.h>
#include <string.h>
#include <assert.h>
#include "lift_videocore_abi.h"
#include "lift_videocore_invalidate.h"
int lift_vc_active;
unsigned hle_guard_hits;
static unsigned calls;
static uint64_t addr;
static size_t len;
void lift_vc_invalidate_memory(uint64_t a, size_t n) { calls++; addr=a; len=n; }
uint64_t lift_fast_memcpy(uint8_t *,uint64_t,uint64_t,uint64_t);
uint64_t lift_fast_memmove(uint8_t *,uint64_t,uint64_t,uint64_t);
uint64_t lift_fast_memset(uint8_t *,uint64_t,uint64_t,uint64_t);
int main(void) {
    uint8_t guest[128]={0};
    lift_fast_memset(guest,8,42,4); assert(!calls);
    lift_vc_active=1;
    assert(lift_fast_memset(guest,8,42,4)==8 && calls==1 && addr==8 && len==4);
    assert(lift_fast_memcpy(guest,16,8,4)==16 && calls==2 && addr==16 && len==4);
    assert(lift_fast_memmove(guest,17,16,3)==17 && calls==3 && addr==17 && len==3);
    lift_fast_memset(guest,8,42,0); assert(calls==3);
    uint64_t args[16]={0}; args[3]=64; args[2]=20; args[5]=96; args[4]=8;
    lift_vc_note_hle_result("sceFiosFHReadSync",args,7); assert(calls==4 && addr==64 && len==7);
    lift_vc_note_hle_result("sceFiosFHPreadSync",args,5); assert(calls==5 && addr==64 && len==5);
    lift_vc_note_hle_result("sceFiosFHReadSync",args,(uint64_t)-1); assert(calls==5);
    lift_vc_note_hle_result("sceFiosFHReadSync",args,21); assert(calls==5);
    lift_vc_note_hle_result("sceKernelMunmap",args,0); assert(calls==6 && addr==96 && len==8);
    lift_vc_note_hle_result("sceKernelMunmap",args,1); assert(calls==6);
    lift_vc_active=0; lift_fast_memset(guest,8,42,4); lift_vc_note_hle_result("sceFiosFHReadSync",args,7); assert(calls==6);
    puts("VC_FAST_INVALIDATION_PASS"); return 0;
}
