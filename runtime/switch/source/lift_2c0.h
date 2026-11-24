/* SPDX-License-Identifier: MIT */
#pragma once
#ifdef __SWITCH__
#define u128 nx_u128
#include <switch.h>
#undef u128
#include <stdio.h>
#include <stdlib.h>
static inline void lift_2c0_bind(const char *name, int guest) {
    u64 allowed=0, before=0, after=0; s32 ideal=-1, priority=-1;
    Result info=svcGetInfo(&allowed,InfoType_CoreMask,CUR_PROCESS_HANDLE,0);
    Result b=svcGetThreadCoreMask(&ideal,&before,CUR_THREAD_HANDLE);
    Result pr=svcGetThreadPriority(&priority,CUR_THREAD_HANDLE);
    u64 g=allowed & (0-allowed), rest=allowed & ~g;
    u64 chosen=guest?g:(rest?(rest & (0-rest)):g);
    Result set=0;
    if(R_SUCCEEDED(info) && chosen) {
        int core=__builtin_ctzll(chosen);
        set=svcSetThreadCoreMask(CUR_THREAD_HANDLE,core,chosen);
    } else {set=info?info:1;}
    Result a=svcGetThreadCoreMask(&ideal,&after,CUR_THREAD_HANDLE);
    fprintf(stderr,"LIFT_2C0 name=%s core_now=%d ideal=%d priority=%d process=%llx before=%llx after=%llx info_rc=%x before_rc=%x priority_rc=%x set_rc=%x after_rc=%x\n",
        name,svcGetCurrentProcessorNumber(),ideal,priority,(unsigned long long)allowed,
        (unsigned long long)before,(unsigned long long)after,info,b,pr,set,a);
    /* Never silently widen the guest executor. Render/audio may retain OS affinity on error. */
    if(guest && (R_FAILED(set)||R_FAILED(a)||after!=chosen)) abort();
}
#else
static inline void lift_2c0_bind(const char *name,int guest){(void)name;(void)guest;}
#endif
