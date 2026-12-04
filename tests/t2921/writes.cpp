extern "C" {
#include "lift_guest_arena.h"
#include <signal.h>
#include <sys/mman.h>
#include <unistd.h>
}
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <assert.h>
static unsigned count,hits;static size_t pages[8];static uint8_t before[8][4096];
static void fault(int,siginfo_t*info,void*){
 uintptr_t address=(uintptr_t)info->si_addr,base=(uintptr_t)guest;
 if(address<base||address>=base+LIFT_GUEST_SIZE||count==8)_exit(91);
 size_t page=(address-base)&~size_t(4095);
 for(unsigned i=0;i<count;i++)if(pages[i]==page)_exit(92);
 pages[count]=page;memcpy(before[count],guest+page,4096);++count;
 if(mprotect(guest+page,4096,PROT_READ|PROT_WRITE))_exit(93);
}
static struct sigaction old;
extern "C" void writes_begin(){
 struct sigaction action{};action.sa_sigaction=fault;action.sa_flags=SA_SIGINFO;sigemptyset(&action.sa_mask);assert(!sigaction(SIGSEGV,&action,&old));
 assert(sysconf(_SC_PAGESIZE)==4096);assert(!mprotect(guest,LIFT_GUEST_SIZE,PROT_READ));
 volatile uint8_t *probe=guest+0x3000000;uint8_t saved=*probe;*probe=saved^0x5a;
 assert(count==1&&pages[0]==0x3000000&&before[0][0]==saved);*probe=saved;
 assert(!mprotect(guest,LIFT_GUEST_SIZE,PROT_READ|PROT_WRITE));count=0;puts("WRITE_GUARD_SELFTEST PASS");
 assert(!mprotect(guest,LIFT_GUEST_SIZE,PROT_READ));
}
extern "C" void writes_end(){
 assert(!mprotect(guest,LIFT_GUEST_SIZE,PROT_READ|PROT_WRITE));assert(!sigaction(SIGSEGV,&old,nullptr));
 unsigned changed=0;for(unsigned i=0;i<count;i++)for(unsigned j=0;j<4096;j++)if(before[i][j]!=guest[pages[i]+j]){++changed;printf("WRITE address=%llx before=%02x after=%02x\n",(unsigned long long)(pages[i]+j),before[i][j],guest[pages[i]+j]);}
 printf("WRITES changed_bytes=%u pages=%u\n",changed,count);assert(count==1&&pages[0]==0x2faf000&&changed==1);
}
