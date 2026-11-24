/* Host-only opt-in observation. Does not change guest data or synchronization. */
#ifndef ME1_OWNER_PROBE_H
#define ME1_OWNER_PROBE_H
#if defined(LIFT_OWNER_PROBE) && defined(LIFT_WG_ENABLED) && !defined(__SWITCH__)
#include <errno.h>
#include <inttypes.h>
static struct { uint64_t word,depth,lo,hi,code_lo,code_hi; int enabled; } owner_cfg;
static int owner_range(uint64_t off,uint64_t len,uint64_t limit){return len<=limit && off<=limit-len;}
static int owner_number(const char *name,uint64_t *out){
 const char *s=getenv(name);if(!s || !*s || *s=='-')return 0;char *end;errno=0;unsigned long long n=strtoull(s,&end,0);if(errno || end==s || *end)return 0;*out=n;return 1;
}
static int owner_stack_range(uint64_t off,uint64_t len){return owner_cfg.lo<=off && off<=owner_cfg.hi && len<=owner_cfg.hi-off && owner_range(off,len,LIFT_GUEST_SIZE);}
static uint64_t owner_word(void){return __atomic_load_n((const uint64_t*)(guest+owner_cfg.word),__ATOMIC_RELAXED);}
static uint32_t owner_depth(void){return __atomic_load_n((const uint32_t*)(guest+owner_cfg.depth),__ATOMIC_RELAXED);}
static int owner_slot(uint64_t word){uint64_t id=word&0x7fffffffffffffffull;return id==0x100?-1:id>=1 && id<=48?(int)id-1:-2;}
static void owner_init(void){
 owner_cfg.enabled=0;if(!getenv("ME1_OWNER_WORD"))return;
 if(!owner_number("ME1_OWNER_WORD",&owner_cfg.word) || !owner_number("ME1_OWNER_DEPTH",&owner_cfg.depth) || !owner_number("ME1_OWNER_STACK_LO",&owner_cfg.lo) || !owner_number("ME1_OWNER_STACK_HI",&owner_cfg.hi) || !owner_number("ME1_OWNER_CODE_LO",&owner_cfg.code_lo) || !owner_number("ME1_OWNER_CODE_HI",&owner_cfg.code_hi) || (owner_cfg.word&7) || (owner_cfg.depth&3) || !owner_range(owner_cfg.word,8,LIFT_GUEST_SIZE) || !owner_range(owner_cfg.depth,4,LIFT_GUEST_SIZE) || owner_cfg.lo>=owner_cfg.hi || owner_cfg.hi>LIFT_GUEST_SIZE || owner_cfg.code_lo>=owner_cfg.code_hi || owner_cfg.code_hi>LIFT_GUEST_SIZE){dprintf(1,"OWNER_CONFIG rejected=1 reason=range_or_parse\n");return;}
 owner_cfg.enabled=1;dprintf(1,"OWNER_CONFIG enabled=1 word=0x%llx depth=0x%llx stack_lo=0x%llx stack_hi=0x%llx code_lo=0x%llx code_hi=0x%llx coherence=endpoint_checks_not_atomic\n",(unsigned long long)owner_cfg.word,(unsigned long long)owner_cfg.depth,(unsigned long long)owner_cfg.lo,(unsigned long long)owner_cfg.hi,(unsigned long long)owner_cfg.code_lo,(unsigned long long)owner_cfg.code_hi);
}
static void owner_observe(void){
 if(!owner_cfg.enabled)return;uint64_t t0=lift_wait_clock_ns(0),w0=owner_word();uint32_t d0=owner_depth();
 for(int s=-1;s<48;s++){LiftWgSnapshot x;if(!lift_wg_read(s,&x)){dprintf(1,"OWNER_SLOT mono_ns=%llu slot=%d coherent=0 reason=record_busy\n",(unsigned long long)t0,s);continue;}if(!x.tid)continue;
 dprintf(1,"OWNER_SLOT mono_ns=%llu slot=%d tid=%llu seq=%llu phase=%llu active=%llu since_ns=%llu hle=%s ret=0x%llx rsp=0x%llx rbp=0x%llx rdi=0x%llx rsi=0x%llx\n",(unsigned long long)t0,s,(unsigned long long)x.tid,(unsigned long long)x.seq,(unsigned long long)x.phase,(unsigned long long)x.active,(unsigned long long)x.since,x.name?(const char*)(uintptr_t)x.name:"none",(unsigned long long)x.args[7],(unsigned long long)x.args[5],(unsigned long long)x.rbp,(unsigned long long)x.args[0],(unsigned long long)x.args[1]);}
 uint32_t d1=owner_depth();uint64_t w1=owner_word(),t1=lift_wait_clock_ns(0);
 dprintf(1,"OWNER_MEMORY begin_ns=%llu end_ns=%llu word0=0x%llx word1=0x%llx depth0=%u depth1=%u owner_slot=%d endpoints_equal=%d coherent=%d atomic_snapshot=0\n",(unsigned long long)t0,(unsigned long long)t1,(unsigned long long)w0,(unsigned long long)w1,d0,d1,owner_slot(w1),w0==w1 && d0==d1,w0==w1 && d0==d1 && ((w1==0 && d1==0) || ((w1&0x7fffffffffffffffull)!=0 && d1>0)));
}
static void owner_chain(uint64_t fp,uint64_t sp,uint64_t stamp,int slot){
 uint64_t stack_lo=sp&~0xfffffull,stack_hi=stack_lo+0x100000;
 for(unsigned i=0;i<16;i++){
  if((fp&7) || fp<sp || fp<stack_lo || fp>stack_hi-16 || !owner_stack_range(fp,16)){dprintf(1,"OWNER_CHAIN_STOP capture_ns=%llu slot=%d index=%u fp=0x%llx reason=invalid_stack_range\n",(unsigned long long)stamp,slot,i,(unsigned long long)fp);break;}
  const uint64_t *p=(const uint64_t*)(guest+fp);uint64_t a=__atomic_load_n(p,__ATOMIC_RELAXED),ret=__atomic_load_n(p+1,__ATOMIC_RELAXED),a2=__atomic_load_n(p,__ATOMIC_RELAXED),ret2=__atomic_load_n(p+1,__ATOMIC_RELAXED);
  int same=a==a2 && ret==ret2,code=ret>=owner_cfg.code_lo && ret<owner_cfg.code_hi;
  dprintf(1,"OWNER_CHAIN capture_ns=%llu slot=%d index=%u fp=0x%llx next=0x%llx ret=0x%llx pair_equal=%d code_range=%d atomic_snapshot=0\n",(unsigned long long)stamp,slot,i,(unsigned long long)fp,(unsigned long long)a,(unsigned long long)ret,same,code);
  if(!same || !code || a<=fp || a-fp>0x100000 || a>stack_hi-16 || !owner_stack_range(a,16)){dprintf(1,"OWNER_CHAIN_STOP capture_ns=%llu slot=%d index=%u reason=%s\n",(unsigned long long)stamp,slot,i,!same?"changed":!code?"noncode_return":"end_or_nonmonotonic");break;}fp=a;
 }
}
#ifdef __aarch64__
static void owner_capture(ucontext_t *uc){
 if(!owner_cfg.enabled || !uc)return;uint64_t w0=owner_word();int slot=me1_current_slot();if(owner_slot(w0)!=slot)return;
 uint64_t t0=lift_wait_clock_ns(0),fp=0,sp=0,ret=0;uint32_t d0=owner_depth();LiftWgSnapshot x;int ready=lift_wg_read(slot,&x);const char *source="unavailable";
 if(ready && x.tid==(uint64_t)syscall(SYS_gettid) && x.active){fp=x.rbp;sp=x.args[5];ret=x.args[7];source="hle_entry";}
 else if(uc->uc_mcontext.regs[28]==(uintptr_t)guest && owner_stack_range(uc->uc_mcontext.regs[26],8)){fp=uc->uc_mcontext.regs[25];sp=uc->uc_mcontext.regs[26];source="guest_register_candidate";}
 dprintf(1,"OWNER_CAPTURE_BEGIN mono_ns=%llu slot=%d tid=%ld word0=0x%llx depth0=%u source=%s host_pc=0x%llx host_lr=0x%llx rsp=0x%llx rbp=0x%llx hle_ret=0x%llx record_ready=%d\n",(unsigned long long)t0,slot,(long)syscall(SYS_gettid),(unsigned long long)w0,d0,source,(unsigned long long)uc->uc_mcontext.pc,(unsigned long long)uc->uc_mcontext.regs[30],(unsigned long long)sp,(unsigned long long)fp,(unsigned long long)ret,ready);
 if(fp && owner_stack_range(sp,8))owner_chain(fp,sp,t0,slot);else dprintf(1,"OWNER_CHAIN_STOP capture_ns=%llu slot=%d reason=no_valid_guest_context\n",(unsigned long long)t0,slot);
 uint32_t d1=owner_depth();uint64_t w1=owner_word();dprintf(1,"OWNER_CAPTURE_END mono_ns=%llu slot=%d word1=0x%llx depth1=%u endpoints_equal=%d atomic_snapshot=0\n",(unsigned long long)lift_wait_clock_ns(0),slot,(unsigned long long)w1,d1,w0==w1 && d0==d1);
}
#else
static void owner_capture(void *uc){(void)uc;}
#endif
#else
#define owner_init() ((void)0)
#define owner_observe() ((void)0)
#define owner_capture(uc) ((void)0)
#endif
#endif
