// SPDX-License-Identifier: GPL-2.0-or-later
// PS4Recomp GuestContext helpers corrected using SwARc 9170ecc1 semantics.
// SwARc: JTM-rootstorm/SwARc, Copyright (c) 2026 JT, MIT.
// PF = even parity of low byte; AF = bit 4 of a ^ b ^ result.
// Undefined flags are left unchanged here; this is a deterministic choice,
// not an architectural preservation guarantee. See flags-contract.json.
#pragma once
#define DEFINE_CPP_FLAGS(N,T,SIGN) \
static inline void flags_szp_u##N(GuestContext*c,T r){ \
 c->zf=r==0;c->sf=(r>>(N-1))&1;c->pf=compute_parity((uint8_t)r); \
} \
static inline void set_flags_add_u##N(GuestContext*c,T a,T b,T r){ \
 c->cf=r<a;c->of=((~(a^b)&(a^r))>>(N-1))&1; \
 c->af=((a^b^r)>>4)&1;flags_szp_u##N(c,r); \
} \
static inline void set_flags_sub_u##N(GuestContext*c,T a,T b,T r){ \
 c->cf=a<b;c->of=(((a^b)&(a^r))>>(N-1))&1; \
 c->af=((a^b^r)>>4)&1;flags_szp_u##N(c,r); \
} \
static inline void set_flags_inc_u##N(GuestContext*c,T a,T r){ \
 c->of=r==SIGN;c->af=((a^1^r)>>4)&1;flags_szp_u##N(c,r); \
} \
static inline void set_flags_dec_u##N(GuestContext*c,T a,T r){ \
 c->of=a==SIGN;c->af=((a^1^r)>>4)&1;flags_szp_u##N(c,r); \
} \
static inline void set_flags_logic_u##N(GuestContext*c,T r){ \
 c->cf=0;c->of=0;flags_szp_u##N(c,r); \
} \
/* op: 0 SHL, 1 SHR, 2 SAR. Counts are raw CL/imm8, before masking. */ \
static inline T flags_shift_u##N(GuestContext*c,T a,unsigned raw,unsigned op){ \
 unsigned k=raw & (N==64?63:31);if(!k)return a; \
 uint64_t v=a,r;unsigned sign=(v>>(N-1))&1; \
 if(op==0){r=k>=N?0:v<<k;if(k<N)c->cf=(v>>(N-k))&1;} \
 else if(op==1){r=k>=N?0:v>>k;if(k<N)c->cf=(v>>(k-1))&1;} \
 else {r=k>=N?(sign?~UINT64_C(0):0):v>>k; \
  if(sign&&k<N)r|=~UINT64_C(0)<<(N-k); \
  c->cf=k>=N?sign:(v>>(k-1))&1;} \
 T result=(T)r;flags_szp_u##N(c,result); \
 if(k==1)c->of=op==0?(((result>>(N-1))&1)^c->cf):op==1?sign:0; \
 return result; \
}
DEFINE_CPP_FLAGS(8,uint8_t,UINT8_C(0x80))
DEFINE_CPP_FLAGS(16,uint16_t,UINT16_C(0x8000))
DEFINE_CPP_FLAGS(32,uint32_t,UINT32_C(0x80000000))
DEFINE_CPP_FLAGS(64,uint64_t,UINT64_C(0x8000000000000000))
#undef DEFINE_CPP_FLAGS
