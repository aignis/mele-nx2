#include <assert.h>
#include <stdint.h>
#include <string.h>
#include <stdio.h>
#include <math.h>
#include <stdlib.h>
typedef struct {uint64_t x4,x5,x6,x16,x30,nzcv,x19,x20,pad;} Input;
typedef struct {uint64_t x3,x4,x5,x6,x16,x30,nzcv,sp,x20,flags;} Snap;
extern void fixture(uint64_t,const Input*,void*,Snap*,void*);
static unsigned char tv[512] __attribute__((aligned(16))),tp[8192] __attribute__((aligned(16))),active[256] __attribute__((aligned(16)));
static uint64_t rng=0x20701520;static uint64_t random64(void){rng^=rng<<13;rng^=rng>>7;rng^=rng<<17;return rng;}
static void* setup(int fallback,unsigned pf,unsigned af){void *ctx=fallback?tp+16:active;*(void**)(tv+504)=tp;*(void**)(tp+0x1e48)=fallback?NULL:active;memset(ctx,0xa5,256);((unsigned char*)ctx)[156]=pf;((unsigned char*)ctx)[157]=af;return ctx;}
static unsigned parity(unsigned x){unsigned count=0;for(int i=0;i<8;i++)count+=(x>>i)&1;return !(count&1);}
static uint64_t guest_flags(const Snap*s){return 0x202|((!(s->nzcv&(1u<<29)))?1:0)|((s->flags&1)<<2)|(((s->flags>>8)&1)<<4)|((s->nzcv&(1u<<30))?64:0)|((s->nzcv&(1u<<31))?128:0)|((s->nzcv&(1u<<28))?2048:0);}
static uint64_t observers(const Snap*s){uint64_t f=guest_flags(s),p=(f>>2)&1;uint64_t jp=p,jnp=!p,setp=p,cmovp=p?0x1234:0x5678;uint64_t lahf=(f&0xd5)|2,pushf=f;uint64_t sahf=(f&~0xd5ull)|(lahf&0xd5);assert(sahf==f);assert(((lahf>>2)&1)==p);assert(((pushf>>4)&1)==((s->flags>>8)&1));return jp|(jnp<<1)|(setp<<2)|(cmovp<<4)|(lahf<<20)|(sahf<<32)|(pushf<<48);}
static void invoke(int mode,const Input*in,int fallback,unsigned pf,unsigned af,Snap*out){void*ctx=setup(fallback,pf,af);fixture(mode,in,ctx,out,tv);assert(out[2].x6==(uintptr_t)ctx);}
static int final_equal(const Snap*a,const Snap*b){return !memcmp(a+2,b+2,sizeof(Snap));}
static unsigned fp_cmp(double a,double b){unsigned p;__asm__ volatile("fcmp %d1,%d2\n cset %w0,vs":"=r"(p):"w"(a),"w"(b):"cc");return p;}
int main(void){
 size_t pairs=0,pf_cases=0,readers=0,transient=0;unsigned badcarry=0,badaf=0;
 for(int fallback=0;fallback<2;fallback++)for(unsigned key=0;key<1024;key++)for(unsigned n=0;n<16;n++)for(unsigned bits=0;bits<4;bits++){
  Input in={random64(),random64(),random64(),random64(),random64(),(uint64_t)n<<28,(uint64_t)key,random64(),(key%17)*16};
  if(key>=256)in.x19=(uint32_t)(key<512?key-256+0x80000000u:key<768?0xffffff00u+key-512:key-768+0x7fffff00u);
  Snap a[3]={0},b[3]={0};invoke(0,&in,fallback,bits&1,bits>>1,a);invoke(1,&in,fallback,bits&1,bits>>1,b);
  assert(!memcmp(a,b,sizeof(Snap))); // state immediately after literal SUBS
  // Transient PF/AF and x4/x5/x6 may differ until overwritten. NZCV and preserved registers cannot.
  assert(a[1].x3==b[1].x3&&a[1].x16==b[1].x16&&a[1].x30==b[1].x30&&a[1].nzcv==b[1].nzcv&&a[1].sp==b[1].sp&&a[1].x20==b[1].x20);
  assert(a[1].x16==in.x16&&a[1].x30==in.x30&&a[1].sp==a[0].sp);
  transient+=(a[1].flags!=b[1].flags);
  assert(final_equal(a,b));assert(observers(a+2)==observers(b+2));readers+=7;
  uint32_t result=(uint32_t)in.x19-1;unsigned carry=(uint32_t)in.x19>=1;uint64_t nzcv=carry?0x60000000:0x80000000;
  assert(a[0].x3==result);assert(a[2].x20==(carry?0:UINT32_MAX));assert(a[2].nzcv==nzcv);
  assert(a[2].x4==1&&a[2].x5==!carry&&a[2].flags==(1|((uint64_t)!carry<<8)));
  assert(a[2].x16==in.x16&&a[2].x30==in.x30&&a[2].sp==a[0].sp);pairs++;
  if(key<2&&n==0&&bits==0){Snap mutant[3];invoke(3,&in,fallback,0,0,mutant);badcarry+=!final_equal(a,mutant);invoke(4,&in,fallback,0,0,mutant);badaf+=!final_equal(a,mutant);}
 }
 for(int fallback=0;fallback<2;fallback++)for(unsigned byte=0;byte<256;byte++)for(unsigned n=0;n<16;n++)for(unsigned bits=0;bits<4;bits++){
  Input in={random64(),random64(),random64(),random64(),random64(),(uint64_t)n<<28,(random64()&~255ull)|byte,random64(),(byte%17)*16};Snap a[3];invoke(2,&in,fallback,bits&1,bits>>1,a);
  unsigned pf=parity(byte),af=((in.x5^(uint32_t)in.x19)>>4)&1;
  assert(a[2].x4==pf&&a[2].x5==af&&a[2].flags==(pf|(af<<8))&&a[2].nzcv==in.nzcv);assert(a[2].x16==in.x16&&a[2].x30==in.x30&&a[2].sp==a[0].sp);
  uint64_t flags=guest_flags(a+2);assert(((flags>>2)&1)==pf);assert(observers(a+2));readers+=7;pf_cases++;
 }
 assert(badcarry&&badaf&&transient);
 uint64_t vals[]={0,0x8000000000000000ull,0x3ff0000000000000ull,0xbff0000000000000ull,0x7ff0000000000000ull,0xfff0000000000000ull,0x7ff8000000000001ull,0x7ff0000000000001ull};unsigned fp_cases=0;
 for(unsigned i=0;i<8;i++)for(unsigned j=0;j<8;j++)for(int fallback=0;fallback<2;fallback++){
  double x,y;memcpy(&x,&vals[i],8);memcpy(&y,&vals[j],8);unsigned expected=isnan(x)||isnan(y);Input in={1,2,3,4,5,0xf0000000,1,7,32};Snap a[3],b[3];
  uint64_t fpcr0,fpsr0,fpcr1,fpsr1;__asm__ volatile("mrs %0,fpcr\n mrs %1,fpsr":"=r"(fpcr0),"=r"(fpsr0));
  unsigned before=fp_cmp(x,y);
  __asm__ volatile("mrs %0,fpsr":"=r"(fpsr0));invoke(0,&in,fallback,0,0,a);__asm__ volatile("mrs %0,fpsr":"=r"(fpsr1));assert(fpsr0==fpsr1);
  unsigned original=fp_cmp(x,y);
  __asm__ volatile("mrs %0,fpsr":"=r"(fpsr0));invoke(1,&in,fallback,0,0,b);__asm__ volatile("mrs %0,fpsr":"=r"(fpsr1));assert(fpsr0==fpsr1);
  unsigned skipped=fp_cmp(x,y);
  __asm__ volatile("mrs %0,fpcr\n mrs %1,fpsr":"=r"(fpcr1),"=r"(fpsr1));
  assert(before==expected&&original==expected&&skipped==expected&&fpcr0==fpcr1);(void)fpsr0;(void)fpsr1;assert(final_equal(a,b));fp_cases++;
 }
 printf("{\"original_jump_pairs\":%zu,\"PF256_cases\":%zu,\"architectural_reader_checks\":%zu,\"FP_comparison_cases\":%u,\"carry_mutants_detected\":%u,\"AF_mutants_detected\":%u,\"transient_flag_differences\":%zu,\"active_and_fallback_helper\":true,\"snapshots\":[\"after_SUBS\",\"after_skipped_range\",\"after_overwrites\"]}\n",pairs,pf_cases,readers,fp_cases,badcarry,badaf,transient);
}
