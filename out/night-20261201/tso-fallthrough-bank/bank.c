#define _GNU_SOURCE
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <stdlib.h>
#include <signal.h>
#include <setjmp.h>
#include <sys/mman.h>
#include <unistd.h>
#include <ucontext.h>
#include "tables.h"
struct Capture { uint64_t x14,x16,x17,x20,x7,nzcv,arena,sp0,sp1,pf,af,x15; int sig,op; uintptr_t addr; };
struct Result { struct Capture c; unsigned char mem[192]; };
extern void bank_call(Fn,uint64_t,uint64_t,uint64_t,uint64_t,uint64_t,struct Capture*);
static sigjmp_buf jump;
static struct Capture cap;
static unsigned char *middle,*work;
static size_t pagesize;
struct Witness { uint64_t pc,addr,guest,arena,nzcv,sp,scratch; int row,mode,op,sig; };
static struct Witness witnesses[3][2][2];
static uint64_t active_guest,active_arena;
static unsigned long cases,interiors,guards,faults,oracle_checks,mutants[8],wrap_cases;
static void fail(const char *s,int row,int mode,uint64_t a) {fprintf(stderr,"FAIL %s row=%d mode=%d guest=%#lx sig=%d op=%d\n",s,row,mode,a,cap.sig,cap.op);exit(2);}
static void handler(int sig,siginfo_t *si,void *ctx) {
 ucontext_t *u=ctx;
 cap.x14=u->uc_mcontext.regs[14];cap.x16=u->uc_mcontext.regs[16];cap.x17=u->uc_mcontext.regs[17];cap.x20=u->uc_mcontext.regs[20];cap.x7=u->uc_mcontext.regs[7];
 cap.nzcv=u->uc_mcontext.pstate&0xf0000000ULL;cap.arena=u->uc_mcontext.regs[28];cap.sp1=u->uc_mcontext.sp;
 cap.pf=u->uc_mcontext.regs[4];cap.af=u->uc_mcontext.regs[5];cap.x15=u->uc_mcontext.regs[15];cap.sig=sig;cap.addr=(uintptr_t)si->si_addr;
 cap.op=0;for(unsigned i=0;i<sizeof(pcs)/sizeof(*pcs);i++)if(pcs[i].pc==u->uc_mcontext.pc){
 cap.op=pcs[i].op;int m=pcs[i].mode;
 if(m<3){struct Witness *w=&witnesses[m][cap.op-1][sig==SIGBUS];if(!w->pc){w->pc=u->uc_mcontext.pc;w->addr=cap.addr;w->guest=active_guest;w->arena=active_arena;w->nzcv=cap.nzcv;w->sp=cap.sp1;w->scratch=cap.x7;w->row=pcs[i].row;w->mode=m;w->op=cap.op;w->sig=sig;}}
 break;}
 if(!cap.op)_exit(90);
 siglongjmp(jump,1);
}
static void snapshot(unsigned char *dst) {memcpy(dst,work,128);memcpy(dst+128,middle,32);memcpy(dst+160,middle+pagesize-32,32);}
__attribute__((noinline)) static struct Result execute(Fn fn,struct Row *r,uint64_t arena,uint64_t guest,uint64_t val,unsigned nzcv,uint64_t scratch,int oracle) {
 struct Result out;unsigned char before[192],expected[192];
 for(unsigned i=0;i<128;i++)work[i]=(unsigned char)(val>>(8*(i%8)));
 memset(middle,0x33,32);memset(middle+pagesize-32,0xc3,32);
 snapshot(before);memcpy(expected,before,192);memset(&cap,0,sizeof(cap));
 uint64_t readval=0;uintptr_t host=(uintptr_t)(arena+guest);
 if(oracle)memcpy(&readval,(void*)host,r->n);
 active_guest=guest;active_arena=arena;
 if(sigsetjmp(jump,1)==0)bank_call(fn,arena,guest,val,(uint64_t)nzcv<<28,scratch,&cap);
 out.c=cap;snapshot(out.mem);
 if(cap.sp0!=cap.sp1||cap.nzcv!=((uint64_t)nzcv<<28)||cap.pf!=0x4444||cap.af!=0x5555||cap.x15!=0x1515||cap.arena!=arena)fail("ABI/SP/NZCV/canary",-1,-1,guest);
 if(cap.sig)faults++;
 if(oracle&&!cap.sig){
  uint64_t p=(guest+r->n-1)^guest, regval=readval;
  if(r->sign){ if(r->n==2)regval=r->bits==32?(uint32_t)(int32_t)(int16_t)readval:(uint64_t)(int64_t)(int16_t)readval;else regval=(uint64_t)(int64_t)(int32_t)readval; }
  uint64_t want14=val,want16=guest,want17=val,want20=val;
  if(r->load){if(r->rd==14)want14=regval;if(r->rd==16)want16=regval;if(r->rd==17)want17=regval;if(r->rd==20)want20=regval;}
  else {uint64_t v=r->rd==16?guest:val;size_t off=host-(uintptr_t)work;if(off+r->n>128)fail("oracle address",-1,-1,guest);memcpy(expected+off,&v,r->n);}
  if(cap.x14!=want14||cap.x16!=want16||cap.x17!=want17||cap.x20!=want20||cap.x7!=((p&16)?p:host)||memcmp(expected,out.mem,192))fail("independent result/memory oracle",-1,-1,guest);
  oracle_checks++;
 }
 return out;
}
static void compare(struct Result a,struct Result b,int row,int mode,uint64_t guest){if(memcmp(&a,&b,sizeof(a)))fail("paired result/memory/fault",row,mode,guest);}
int main(void){
 pagesize=sysconf(_SC_PAGESIZE);unsigned char *p=mmap(0,pagesize*3,PROT_NONE,MAP_PRIVATE|MAP_ANONYMOUS,-1,0);if(p==MAP_FAILED)return 3;
 middle=p+pagesize;if(mprotect(middle,pagesize,PROT_READ|PROT_WRITE))return 4;work=middle+128;
 struct sigaction sa={0};sa.sa_sigaction=handler;sa.sa_flags=SA_SIGINFO;sigemptyset(&sa.sa_mask);sigaction(SIGSEGV,&sa,0);sigaction(SIGBUS,&sa,0);
 const uint64_t vals[]={0,~0ULL,0x8000800080008000ULL,0x7fff7fff7fff7fffULL,0xa55ac33cf00f8180ULL};
 unsigned nr=sizeof(rows)/sizeof(*rows);
 for(unsigned row=0;row<nr;row++){struct Row *r=rows+row;
  for(unsigned res=0;res<32;res++)for(unsigned align=0;align<16;align++)for(unsigned high=0;high<2;high++)for(unsigned vi=0;vi<5;vi++){
   uint64_t guest=(high?UINT64_MAX-31:0)+res,arena=(uintptr_t)(work+res+align)-guest,val=vals[vi];unsigned flags=(res+align+vi)&15;
   struct Result a=execute(r->fn[0],r,arena,guest,val,flags,0x1234,1);
   for(int mode=1;mode<3;mode++)compare(a,execute(r->fn[mode],r,arena,guest,val,flags,0x1234,1),row,mode,guest);
   if(high&&guest+r->n-1<guest)wrap_cases++;
   if(!high&&vi==2)for(int mode=3;mode<8;mode++){struct Result b=execute(r->fn[mode],r,arena,guest,val,flags,0x1234,0);if(memcmp(&a,&b,sizeof(a)))mutants[mode]++;}
   cases++;
  }
  for(unsigned flag=0;flag<16;flag++){
   struct Result a=execute(r->fn[0],r,(uintptr_t)work,0,vals[2],flag,0x1234,1);
   for(int mode=1;mode<3;mode++){compare(a,execute(r->fn[mode],r,(uintptr_t)work,0,vals[2],flag,0x1234,1),row,mode,0);}cases++;
  }
  for(unsigned k=0;k<10;k++)if(r->interior[0][k])for(unsigned flag=0;flag<16;flag++){
   struct Result a=execute(r->interior[0][k],r,(uintptr_t)work,0,vals[2],flag,(uintptr_t)work,0);
   for(int mode=1;mode<3;mode++){compare(a,execute(r->interior[mode][k],r,(uintptr_t)work,0,vals[2],flag,(uintptr_t)work,0),row,mode,0);}interiors++;
  }
  /* Wrong remap: old host entry must not target candidate slow memory entry. */
  struct Result e=execute(r->interior[0][3],r,(uintptr_t)work,0,vals[2],15,0x1234,0);
  struct Result bad=execute(r->interior[1][6],r,(uintptr_t)work,0,vals[2],15,0x1234,0);if(memcmp(&e,&bad,sizeof(e)))mutants[0]++;
  uintptr_t targets[]={(uintptr_t)middle-16,(uintptr_t)middle+pagesize,(uintptr_t)middle+pagesize-r->n+1,(uintptr_t)middle+pagesize-1,(uintptr_t)middle+pagesize-16,(uintptr_t)middle,(uintptr_t)middle+pagesize-r->n};
  for(unsigned ti=0;ti<7;ti++)for(unsigned flag=0;flag<16;flag++){
   uint64_t arena=(uintptr_t)middle,guest=targets[ti]-arena;
   struct Result a=execute(r->fn[0],r,arena,guest,vals[2],flag,0x1234,0);
   for(int mode=1;mode<3;mode++)compare(a,execute(r->fn[mode],r,arena,guest,vals[2],flag,0x1234,0),row,mode,guest);
   if(ti<4&&!a.c.sig){fail("guard did not fault",row,0,guest);}if(ti>=4&&a.c.sig){fail("last valid access unexpectedly faulted",row,0,guest);}guards++;
  }
 }
 if(!faults||!wrap_cases||!mutants[0]||!mutants[4]||!mutants[5]||!mutants[6]||!mutants[7])return 8;
 printf("{\"status\":\"PASS_QEMU_FUNCTIONAL_ONLY\",\"rows\":%u,\"paired_cases\":%lu,\"interior_cases\":%lu,\"guard_cases\":%lu,\"fault_invocations\":%lu,\"oracle_checks\":%lu,\"predicate_wrap_cases\":%lu,\"mutant_mismatches\":[",nr,cases,interiors,guards,faults,oracle_checks,wrap_cases);
 for(unsigned m=0;m<8;m++){printf("%s%lu",m?",":"",mutants[m]);}printf("],\"fault_witnesses\":[");unsigned wn=0;
 for(int m=0;m<3;m++)for(int op=0;op<2;op++)for(int sg=0;sg<2;sg++){struct Witness *w=&witnesses[m][op][sg];if(w->pc){printf("%s{\"pc\":%lu,\"addr\":%lu,\"guest\":%lu,\"arena\":%lu,\"nzcv\":%lu,\"sp\":%lu,\"scratch\":%lu,\"row\":%d,\"mode\":%d,\"op\":%d,\"signal\":%d}",wn++?",":"",w->pc,w->addr,w->guest,w->arena,w->nzcv,w->sp,w->scratch,w->row,w->mode,w->op,w->sig);}}
 puts("]}");return 0;
}
