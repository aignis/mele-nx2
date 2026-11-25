/* SPDX-License-Identifier: MIT */
#ifndef LIFT_AFFINITY_POLICY_H
#define LIFT_AFFINITY_POLICY_H
#include <stdint.h>
static inline uint64_t lift_affinity_nth(uint64_t mask,unsigned ordinal) {
 while(ordinal-- && mask)mask &= mask-1;
 return mask & (0-mask);
}
/* Match native owner masks (32 bits). Six effective rights are mandatory;
 * extra rights do not expand the partition or create new guest threads. */
static inline int lift_affinity_six_available(uint64_t mask) {
 return mask<=UINT32_MAX && lift_affinity_nth(mask,5)!=0;
}
static inline uint32_t lift_affinity_guest_four(uint64_t mask) {
 if(!lift_affinity_six_available(mask))return 0;
 uint32_t out=0;for(unsigned i=0;i<4;i++)out|=(uint32_t)lift_affinity_nth(mask,i);
 return out;
}
/* Eden policy: preferred processor plus the entire granted process mask.
 * Small profiles retain strict single-core binding. */
static inline uint64_t lift_affinity_requested(uint64_t process,uint64_t preferred) {
#ifdef LIFT_T73_SIX_CORE
 (void)preferred;return process;
#else
 (void)process;return preferred;
#endif
}
static inline int lift_affinity_binding_valid(uint64_t process,uint64_t preferred,
 uint64_t applied,int ideal,int observed) {
 if(!preferred || observed<0 || observed>=64)return 0;
#ifdef LIFT_T73_SIX_CORE
 return applied==process && (preferred&process)==preferred &&
        ideal==__builtin_ctzll(preferred) && (applied&(UINT64_C(1)<<observed));
#else
 (void)process;(void)ideal;
 return applied==preferred && observed==__builtin_ctzll(preferred);
#endif
}
#endif
