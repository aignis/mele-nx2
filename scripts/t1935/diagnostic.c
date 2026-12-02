#define _GNU_SOURCE
#include <signal.h>
#include <ucontext.h>
#include <stdint.h>
#include <unistd.h>
#include <sys/auxv.h>
/* No sampling, PC adjustment or signal recovery. Fatal signals are recorded
 * using write(2) and a bounded local formatter, then terminate the process. */
static char *text(char *p,const char *s){while(*s)*p++=*s++;return p;}
static char *hex(char *p,uint64_t v){p=text(p,"0x");for(int i=60;i>=0;i-=4)*p++="0123456789abcdef"[(v>>i)&15];return p;}
static void fault(int sig,siginfo_t *si,void *ctx){
 ucontext_t *u=ctx;char b[2048],*p=b;
 p=text(p,"T1935_FATAL signal=");p=hex(p,sig);p=text(p," code=");p=hex(p,si->si_code);
 p=text(p," pc=");p=hex(p,u->uc_mcontext.pc);p=text(p," instruction=");p=hex(p,*(volatile uint32_t *)(uintptr_t)u->uc_mcontext.pc);
 p=text(p," sp=");p=hex(p,u->uc_mcontext.sp);p=text(p," pstate=");p=hex(p,u->uc_mcontext.pstate);*p++='\n';
 for(int i=0;i<31;i++){*p++='x';if(i>=10)*p++='0'+i/10;*p++='0'+i%10;*p++='=';p=hex(p,u->uc_mcontext.regs[i]);*p++=i%4==3?'\n':' ';}*p++='\n';
 (void)write(STDERR_FILENO,b,(size_t)(p-b));_exit(128+sig);
}
__attribute__((constructor)) static void install(void){
 char b[160],*p=b;p=text(p,"T1935_CAPS AT_HWCAP=");p=hex(p,getauxval(AT_HWCAP));p=text(p," AT_HWCAP2=");p=hex(p,getauxval(AT_HWCAP2));*p++='\n';write(STDERR_FILENO,b,p-b);
 struct sigaction a={0};a.sa_sigaction=fault;a.sa_flags=SA_SIGINFO;sigemptyset(&a.sa_mask);sigaction(SIGILL,&a,0);
}
