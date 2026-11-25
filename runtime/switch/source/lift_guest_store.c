/* SPDX-License-Identifier: MIT */
#include "lift_guest_store.h"
#include "lift_guest_arena.h"
#include "lift_vc_memory_lease.h"
#include "guest_context.h"
#include "lift_sync.h"
#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>
uint64_t lift_guest_store_acquire(uint64_t address,uint64_t bytes){
 uintptr_t base=(uintptr_t)guest,ctx=(uintptr_t)lift_guest_context_current();
 /* One whole overflow-safe byte interval, including every page fragment. */
 if(bytes && address>=base && address-base<LIFT_GUEST_SIZE && bytes<=LIFT_GUEST_SIZE-(address-base)){
  lift_sync_assert_unlocked();
  uint64_t token=lift_vc_memory_write_acquire(address-base,bytes);
  if(token && token!=UINT64_MAX)return token;
  fprintf(stderr,"LIFT_GUEST_STORE_LEASE_FAILED address=0x%llx bytes=%llu\n",(unsigned long long)(address-base),(unsigned long long)bytes);abort();
 }
 /* The only non-guest exception is this OS owner's private ABI2 context. */
 if(bytes && address>=ctx && address-ctx<sizeof(LiftGuestContext) && bytes<=sizeof(LiftGuestContext)-(address-ctx))return UINT64_MAX;
 fprintf(stderr,"LIFT_GUEST_STORE_UNKNOWN address=0x%llx bytes=%llu\n",(unsigned long long)address,(unsigned long long)bytes);abort();
}
void lift_guest_store_release(uint64_t token){
 if(token==UINT64_MAX)return;
 if(!token)abort();
 lift_vc_memory_write_release(token);
}
