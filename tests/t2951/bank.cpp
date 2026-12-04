#include "machine.h"
#include <fenv.h>
void candidate(GuestContext*);void native_step(GuestContext*);
[[noreturn]] void fail(uint64_t pc){fprintf(stderr,"FAIL pc=%llx\n",(unsigned long long)pc);exit(2);}
struct Snapshot {uint64_t pc,rax;uint32_t vectors[16][8];uint8_t memory[0x100];};
static Snapshot snap(GuestContext*c){Snapshot s={};s.pc=c->rip;s.rax=c->rax;for(int j=0;j<16;j++){memcpy(s.vectors[j],&c->xmm[j],16);memcpy(s.vectors[j]+4,&c->ymmh[j],16);}memcpy(s.memory,c->mem_base+0x2646900,0x100);return s;}
int main(int argc,char**argv){
 if(argc!=3)return 2;FILE*f=fopen(argv[1],"rb");if(!f)return 2;
 uint8_t*image=(uint8_t*)malloc(0x3000000);size_t n=fread(image,1,0x3000000,f);fclose(f);if(n<0x2646998)return 2;
 FILE*oracle=fopen(argv[2],
#ifdef GENERATE_ORACLE
 "wb"
#else
 "rb"
#endif
 );if(!oracle)return 2;
 fesetround(FE_TONEAREST);
#ifdef GENERATE_ORACLE
 unsigned mx=0x1f80;asm volatile("ldmxcsr %0"::"m"(mx));
#else
 uint64_t fpcr=0;asm volatile("msr fpcr,%0"::"r"(fpcr));
#endif
 uint64_t frequencies[]={16777219ULL,1000000000ULL};for(uint64_t hz: frequencies){
 GuestContext c={};c.mem_size=0x3000000;c.mem_base=(uint8_t*)malloc(c.mem_size);memcpy(c.mem_base,image,n);memset(c.mem_base+0x2646900,0xa5,0x100);c.rax=hz;c.rip=0x2c11f;c.mxcsr=0x1f80;c.cf=1;c.zf=1;c.pf=1;
 for(int j=0;j<16;j++)for(int k=0;k<4;k++){c.xmm[j].u32[k]=0x41000000+j*0x1000+k*0x100;c.ymmh[j].u32[k]=0xdead0000+j*16+k;}
 for(int j=1;j<=5;j++)memcpy(&c.xmm[j].u32[0],image+0x1cfacf4+(j-1)*4,4);
 unsigned steps=0;while(c.rip!=0x2c196){uint64_t pc=c.rip;
#ifdef GENERATE_ORACLE
 native_step(&c);Snapshot s=snap(&c);if(fwrite(&s,sizeof s,1,oracle)!=1)return 2;
#else
 candidate(&c);Snapshot s=snap(&c),expected;if(fread(&expected,sizeof expected,1,oracle)!=1)return 2;
 if(memcmp(&s,&expected,sizeof s)){fprintf(stderr,"FIRST_DISAGREEMENT hz=%llu pc=%llx xmm0=%08x expected=%08x\n",(unsigned long long)hz,(unsigned long long)pc,s.vectors[0][0],expected.vectors[0][0]);return 2;}
#endif
 if(c.cf!=1||c.zf!=1||c.pf!=1||c.mxcsr!=0x1f80)fail(pc);
 if(pc==0x2c11f||pc==0x2c142)printf("TRACE hz=%llu pc=%llx xmm0=%08x lane1=%08x ymmh0=%08x\n",(unsigned long long)hz,(unsigned long long)pc,c.xmm[0].u32[0],c.xmm[0].u32[1],c.ymmh[0].u32[0]);steps++;
 }
 uint64_t a,b;memcpy(&a,c.mem_base+0x26012c0,8);memcpy(&b,c.mem_base+0x26012c8,8);if(a!=hz||b!=hz)fail(c.rip);
 printf("FACTORS hz=%llu steps=%u",(unsigned long long)hz,steps);for(int j=0;j<10;j++){uint32_t bits;memcpy(&bits,c.mem_base+0x2646970+j*4,4);printf(" %08x",bits);}puts("");free(c.mem_base);
 }
 fclose(oracle);puts("PASS two frequencies; every instruction; ten factors; XMM lanes and YMMH");
}
