// SPDX-License-Identifier: GPL-2.0-or-later
#include "machine.h"
#include <assert.h>
#include <stdio.h>
#include <inttypes.h>
void shift_step(GuestContext*);
struct Record { uint64_t op,bits,a,b,initial,result,flags,defined,preserved; };
static_assert(sizeof(Record)==72,"oracle record layout");
static uint64_t pack(GuestContext&c){return c.cf|(uint64_t(c.pf)<<2)|(uint64_t(c.af)<<4)|(uint64_t(c.zf)<<6)|(uint64_t(c.sf)<<7)|(uint64_t(c.of)<<11)|(uint64_t(c.df)<<10);}
static void unpack(GuestContext&c,uint64_t f){c.cf=f&1;c.pf=(f>>2)&1;c.af=(f>>4)&1;c.zf=(f>>6)&1;c.sf=(f>>7)&1;c.of=(f>>11)&1;c.df=(f>>10)&1;}
[[noreturn]] void fail(uint64_t pc){fprintf(stderr,"missing shift PC %llx\n",(unsigned long long)pc);abort();}
#ifdef GENERATE_ORACLE
#define HARDWARE(INST,SUFFIX,MOD) asm volatile("pushfq; pop %[saved]; push %[init]; popfq; " INST SUFFIX " %" MOD "[b], %" MOD "[a]; pushfq; pop %[flags]; push %[saved]; popfq" : [a]"+&r"(a),[flags]"=&r"(f),[saved]"=&r"(saved) : [b]"c"(b),[init]"r"(init) : "cc","memory")
#define UNARY(INST,SUFFIX,MOD) asm volatile("pushfq; pop %[saved]; push %[init]; popfq; " INST SUFFIX " %" MOD "[a]; pushfq; pop %[flags]; push %[saved]; popfq" : [a]"+&r"(a),[flags]"=&r"(f),[saved]"=&r"(saved) : [init]"r"(init) : "cc","memory")
#define OP_WIDTH(SUFFIX,MOD) switch(op){case 0:HARDWARE("add",SUFFIX,MOD);break;case 1:HARDWARE("sub",SUFFIX,MOD);break;case 2:UNARY("inc",SUFFIX,MOD);break;case 3:UNARY("dec",SUFFIX,MOD);break;case 4:HARDWARE("and",SUFFIX,MOD);break;case 5:HARDWARE("shl",SUFFIX,"b");break;case 6:HARDWARE("shr",SUFFIX,"b");break;case 7:HARDWARE("sar",SUFFIX,"b");break;}
// Shift destination must use operand width, while source always uses CL.
#undef OP_WIDTH
#define SHIFT(INST,SUFFIX,MOD) asm volatile("pushfq; pop %[saved]; push %[init]; popfq; " INST SUFFIX " %%cl, %" MOD "[a]; pushfq; pop %[flags]; push %[saved]; popfq" : [a]"+&r"(a),[flags]"=&r"(f),[saved]"=&r"(saved) : "c"(b),[init]"r"(init) : "cc","memory")
#define OP_WIDTH(SUFFIX,MOD) switch(op){case 0:HARDWARE("add",SUFFIX,MOD);break;case 1:HARDWARE("sub",SUFFIX,MOD);break;case 2:UNARY("inc",SUFFIX,MOD);break;case 3:UNARY("dec",SUFFIX,MOD);break;case 4:HARDWARE("and",SUFFIX,MOD);break;case 5:SHIFT("shl",SUFFIX,MOD);break;case 6:SHIFT("shr",SUFFIX,MOD);break;case 7:SHIFT("sar",SUFFIX,MOD);break;}
static void hardware(Record&r){uint64_t a=r.a,b=r.b,init=r.initial|0x202,f,saved;unsigned op=r.op;switch(r.bits){case 8:OP_WIDTH("b","b");break;case 16:OP_WIDTH("w","w");break;case 32:OP_WIDTH("l","k");break;case 64:OP_WIDTH("q","q");break;}r.result=a&(UINT64_MAX>>(64-r.bits));r.flags=f;}
int main(int argc,char**argv){assert(argc==2);FILE*out=fopen(argv[1],"wb");assert(out);unsigned cases=0;
 unsigned widths[]={8,16,32,64};for(unsigned bits:widths){
 uint64_t mask=UINT64_MAX>>(64-bits),sign=UINT64_C(1)<<(bits-1);
 uint64_t values[]={0,1,0xf,0x10,0x7f,0x80,sign-1,sign,mask};
 for(unsigned op=0;op<8;op++)for(uint64_t a:values)for(uint64_t b:values)for(unsigned flags=0;flags<128;flags++){
  // Extra count cases below add masked-zero and boundary counts explicitly.
  GuestContext c{};c.cf=flags&1;c.pf=(flags>>1)&1;c.af=(flags>>2)&1;c.zf=(flags>>3)&1;c.sf=(flags>>4)&1;c.of=(flags>>5)&1;c.df=(flags>>6)&1;
  Record r{op,bits,a&mask,b,pack(c),0,0,0,0};
  if(op<=1){r.defined=0x8d5;r.preserved=0x400;}else if(op<=3){r.defined=0x8d4;r.preserved=0x401;}else if(op==4){r.defined=0x8c5;r.preserved=0x400;}else{
   unsigned count=b&(bits==64?63:31);r.preserved=0x400;
   if(!count){r.preserved=0xcd5;}else {r.defined=0xc4;if(count<bits||op==7)r.defined|=1;if(count==1)r.defined|=0x800;}
  }
  hardware(r);assert(fwrite(&r,sizeof r,1,out)==1);cases++;
 }
 // Dedicated raw counts 0,32,64,96,128,255, plus operand-width boundaries.
 unsigned counts[]={0,1,bits-1,bits,bits+1,31,32,63,64,96,128,255};
 for(unsigned op=5;op<8;op++)for(uint64_t a:values)for(unsigned b:counts)for(unsigned f=0;f<128;f++){
  GuestContext c{};c.cf=f&1;c.pf=(f>>1)&1;c.af=(f>>2)&1;c.zf=(f>>3)&1;c.sf=(f>>4)&1;c.of=(f>>5)&1;c.df=(f>>6)&1;
  Record r{op,bits,a&mask,b,pack(c),0,0,0,0x400};unsigned k=b&(bits==64?63:31);if(!k)r.preserved=0xcd5;else{r.defined=0xc4;if(k<bits||op==7)r.defined|=1;if(k==1)r.defined|=0x800;}hardware(r);assert(fwrite(&r,sizeof r,1,out)==1);cases++;
 }
 }
 fclose(out);printf("{\"oracle_cases\":%u}\n",cases);
}
#else
#define WIDTH(N,T) case N: switch(r.op){case 0:result=(T)(r.a+r.b);set_flags_add_u##N(&c,(T)r.a,(T)r.b,(T)result);break;case 1:result=(T)(r.a-r.b);set_flags_sub_u##N(&c,(T)r.a,(T)r.b,(T)result);break;case 2:result=(T)(r.a+1);set_flags_inc_u##N(&c,(T)r.a,(T)result);break;case 3:result=(T)(r.a-1);set_flags_dec_u##N(&c,(T)r.a,(T)result);break;case 4:result=(T)(r.a&r.b);set_flags_logic_u##N(&c,(T)result);break;}break;
int main(int argc,char**argv){assert(argc==2);FILE*in=fopen(argv[1],"rb");assert(in);Record r;unsigned cases=0,zeros=0;uint64_t up=0,down=0;
 while(fread(&r,sizeof r,1,in)==1){GuestContext c{};unpack(c,r.initial);uint64_t result=0;
 if(r.op<5){switch(r.bits){WIDTH(8,uint8_t) WIDTH(16,uint16_t) WIDTH(32,uint32_t) WIDTH(64,uint64_t)}}
 else {unsigned index=(r.bits==8?0:r.bits==16?1:r.bits==32?2:3)*3+(r.op-5);c.rip=0x1000+index*16;c.rax=r.a;c.rcx=r.b;shift_step(&c);result=c.rax&(UINT64_MAX>>(64-r.bits));unsigned length=r.bits==8||r.bits==32?2:3;assert(c.rip==0x1000+index*16+length);if(!(r.b&(r.bits==64?63:31)))zeros++;}
 uint64_t actual=pack(c),compare=r.defined|r.preserved;
 if(result!=r.result||((actual^r.flags)&compare)||((actual^r.initial)&r.preserved)){fprintf(stderr,"flag mismatch case=%u op=%llu bits=%llu a=%llx b=%llx init=%llx result=%llx expected=%llx flags=%llx expected=%llx mask=%llx\n",cases,(unsigned long long)r.op,(unsigned long long)r.bits,(unsigned long long)r.a,(unsigned long long)r.b,(unsigned long long)r.initial,(unsigned long long)result,(unsigned long long)r.result,(unsigned long long)actual,(unsigned long long)r.flags,(unsigned long long)compare);return 1;}
 up|=(~r.initial&actual)&r.defined;down|=(r.initial&~actual)&r.defined;cases++;
 }
 assert(feof(in));fclose(in);assert((up&0x8d5)==0x8d5&&(down&0x8d5)==0x8d5&&zeros);
 printf("{\"result\":\"PASS\",\"cases\":%u,\"effective_zero_count_preserved\":%u,\"defined_0_to_1_mask\":%llu,\"defined_1_to_0_mask\":%llu}\n",cases,zeros,(unsigned long long)up,(unsigned long long)down);
}
#endif
