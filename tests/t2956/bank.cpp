#include "machine.h"
#include "sites.h"
#include <fenv.h>
void candidate(GuestContext*);void native_step(GuestContext*);
[[noreturn]] void fail(uint64_t pc){fprintf(stderr,"FAIL pc=%llx\n",(unsigned long long)pc);exit(2);}
struct Snapshot{uint64_t next;uint8_t vectors[16][32];};
static Snapshot snap(GuestContext*c){Snapshot s={};s.next=c->rip;for(int j=0;j<16;j++){memcpy(s.vectors[j],&c->xmm[j],16);memcpy(s.vectors[j]+16,&c->ymmh[j],16);}return s;}
int main(int argc,char**argv){if(argc!=2)return 2;FILE*f=fopen(argv[1],
#ifdef GENERATE_ORACLE
"wb"
#else
"rb"
#endif
);if(!f)return 2;fesetround(FE_TONEAREST);
#ifdef GENERATE_ORACLE
unsigned mx=0x1f80;asm volatile("ldmxcsr %0"::"m"(mx));
#else
uint64_t fpcr=0;asm volatile("msr fpcr,%0"::"r"(fpcr));
#endif
unsigned total=0,bad=0;
for(const Site&site:sites){unsigned failures=0;for(unsigned t=0;t<32;t++){
 GuestContext c={};c.rip=site.pc;c.cf=c.zf=c.pf=1;c.mxcsr=0x1f80;c.rax=0x1234;
 for(int j=0;j<16;j++)for(int k=0;k<4;k++){c.xmm[j].u32[k]=0x12340000u+j*0x1000+k*0x101+t;c.ymmh[j].u32[k]=0xdead0000u+j*16+k+t;}
 const char*op=site.op;bool integer=strncmp(op,"VP",2)==0;bool dbl=strstr(op,"PD")||strstr(op,"SD");
 for(int which=0;which<2;which++){int j=which?site.src2:site.src1;
  if(integer){for(int k=0;k<4;k++)c.xmm[j].u32[k]=(which?0x00304050u:0x0180c040u)+(t*123457+k*65539);}
  else if(dbl){for(int k=0;k<2;k++)c.xmm[j].f64[k]=(which?3.5:1.25)+k*0.75+t*0.125;}
  else{for(int k=0;k<4;k++)c.xmm[j].f32[k]=(which?3.5f:1.25f)+k*0.75f+t*0.125f;}
 }
 if(!strcmp(op,"VCVTSS2SD"))c.xmm[site.src2].f32[0]=3.5f+t*0.125f;
 if(strstr(op,"VPSLL")||strstr(op,"VPSRL")){unsigned counts[]={0,1,7,31,32,63,64,127};c.xmm[site.src2].u64[0]=counts[t%8];}
 GuestContext before=c;
#ifdef GENERATE_ORACLE
 native_step(&c);Snapshot actual=snap(&c);if(fwrite(&actual,sizeof actual,1,f)!=1)return 2;
#else
 candidate(&c);Snapshot actual=snap(&c),expected;if(fread(&expected,sizeof expected,1,f)!=1)return 2;
 if(memcmp(&actual,&expected,sizeof actual)){failures++;bad++;if(failures==1){uint32_t a,b;memcpy(&a,actual.vectors[site.dst],4);memcpy(&b,expected.vectors[site.dst],4);printf("DISAGREE pc=%llx op=%s t=%u low32=%08x expected=%08x\n",(unsigned long long)site.pc,op,t,a,b);}}
#endif
 before.rip=c.rip;for(int j=0;j<16;j++){before.xmm[j]=c.xmm[j];before.ymmh[j]=c.ymmh[j];}if(memcmp(&before,&c,sizeof c))fail(site.pc);total++;
 }
 printf("SITE pc=%llx op=%s cases=32 disagreements=%u\n",(unsigned long long)site.pc,site.op,failures);
}
printf("TOTAL cases=%u disagreements=%u\n",total,bad);fclose(f);return bad?2:0;
}
