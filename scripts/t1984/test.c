int t1964_task_event(unsigned p,void*u){(void)p;(void)u;return 0;}
int t1964_task_init(void){return 1;}
void t1964_cut(const char *p){(void)p;}
#define _GNU_SOURCE
#include <signal.h>
#include <ucontext.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>
#include <assert.h>
#include <sys/wait.h>
#include "lift_guest_arena.h"
#include "witness.h"
uint8_t *guest;
static time_t simulated_time=100;
int clock_gettime(clockid_t clock,struct timespec *t){(void)clock;t->tv_sec=simulated_time;t->tv_nsec=0;return 0;}
int me1_current_slot(void){return -1;}
static void put(uint64_t a,const void *p,size_t n){memcpy(guest+a,p,n);}
static void q(uint64_t a,uint64_t x){put(a,&x,8);}
static void d(uint64_t a,uint32_t x){put(a,&x,4);}
extern void probe(uint8_t*,uint64_t,uint64_t);
extern char probe_instruction[],probe_aux[];
__asm__(".text\n.global probe\nprobe:\nstp x19,x26,[sp,#-32]!\nstr x28,[sp,#16]\nmov x28,x0\nmov x26,x1\nmov x19,x2\nmov x16,#0xa0000000\nmsr nzcv,x16\n.global probe_aux\nprobe_aux:\nmovz x16,#0x69a8\n.global probe_instruction\nprobe_instruction:\nldr x16,[x28,x26]\nmrs x17,nzcv\nmov x16,#0xa0000000\ncmp x17,x16\nb.eq 2f\nbrk #6\n2:\nldr x16,[x28,x26]\ncmp x16,#123\nb.eq 1f\nbrk #5\n1:\nldr x28,[sp,#16]\nldp x19,x26,[sp],#32\nret\n");
int main(void){
 guest=mmap(0,LIFT_GUEST_SIZE,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_ANONYMOUS|MAP_NORESERVE,-1,0);assert(guest!=MAP_FAILED);
 q(0x263cea0,0x10000);q(0x1048,0x2000);d(0x1050,0);d(0x2050,32);q(0x2048,0);memcpy(guest+0x1000c,"TheWorld",9);memcpy(guest+0x1002c,"MapNOR01",9);
 unsigned char unchanged[0x2010];memcpy(unchanged,guest+0x1000,sizeof unchanged);
 t1984_state(0,1);assert(!memcmp(unchanged,guest+0x1000,sizeof unchanged));
 struct world_result r=wdecode(t1948_read,LIFT_GUEST_SIZE,0x1000);assert(r.valid&&r.count==2&&!strcmp(r.nodes[1].name,"MapNOR01"));
 d(0x2054,2);r=wdecode(t1948_read,LIFT_GUEST_SIZE,0x1000);assert(r.valid&&!strcmp(r.nodes[1].name,"MapNOR01_1"));d(0x2054,0);
 guest[0x10023]=0x40;uint16_t wide[]={0x4e2d,0xd83d,0xde00,0};memcpy(guest+0x1002c,wide,sizeof wide);r=wdecode(t1948_read,LIFT_GUEST_SIZE,0x1000);assert(r.valid&&!strcmp(r.nodes[1].name,"\xe4\xb8\xad\xf0\x9f\x98\x80"));
 wide[2]='x';memcpy(guest+0x1002c,wide,sizeof wide);r=wdecode(t1948_read,LIFT_GUEST_SIZE,0x1000);assert(!r.valid&&!strcmp(r.error,"invalid_utf16"));
 guest[0x10023]=0;memset(guest+0x1002c,'x',W_CHARS);r=wdecode(t1948_read,LIFT_GUEST_SIZE,0x1000);assert(!r.valid&&!strcmp(r.error,"name_length_limit"));memcpy(guest+0x1002c,"MapNOR01",9);
 q(0x2048,0x1000);r=wdecode(t1948_read,LIFT_GUEST_SIZE,0x1000);assert(!r.valid&&!strcmp(r.error,"outer_cycle"));q(0x2048,0);
 r=wdecode(t1948_read,LIFT_GUEST_SIZE,0);assert(!r.valid&&!strcmp(r.error,"null_world"));r=wdecode(t1948_read,LIFT_GUEST_SIZE,LIFT_GUEST_SIZE-4);assert(!r.valid&&!strcmp(r.error,"object_range"));
 q(0x263cea0,0);r=wdecode(t1948_read,LIFT_GUEST_SIZE,0x1000);assert(!r.valid);q(0x263cea0,0x10000);
 assert(munmap(guest+0x10000,4096)==0);r=wdecode(t1948_read,LIFT_GUEST_SIZE,0x1000);assert(!r.valid);assert(mmap(guest+0x10000,4096,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_ANONYMOUS|MAP_FIXED,-1,0)==guest+0x10000);memcpy(guest+0x1000c,"TheWorld",9);memcpy(guest+0x1002c,"MapNOR01",9);
 char addr[32];snprintf(addr,sizeof addr,"%p",probe_instruction);setenv("ME1_T1948_RET_PC",addr,1);setenv("ME1_PAD_SCRIPT","3-3.3:0x4000",1);q(0x3000,123);q(0x275a880,0x1000);
 char sites[120];snprintf(sites,sizeof sites,"%llx:d28d3510:cb0364",(unsigned long long)(uintptr_t)probe_aux);setenv("ME1_T1957_SITES",sites,1);assert(!t1948_install());probe(guest,0x3000,0);assert(!t1948_done);
 memcpy(guest+0x1002c,"entrymenu",10);probe(guest,0x3000,1);assert(!t1948_done&&*getenv("ME1_PAD_SCRIPT"));
 memcpy(guest+0x1002c,"MapNOR01",9);probe(guest,0x3000,0);assert(!t1948_done&&*getenv("ME1_PAD_SCRIPT"));
 probe(guest,0x3000,1);assert(t1948_done&&!*getenv("ME1_PAD_SCRIPT"));
 ucontext_t u={0};u.uc_mcontext.pstate=0xa0000000;u.uc_mcontext.regs[15]=0x123456789abcdef0ull;
 assert(t1957_emulate(&u,0xaa0f03f0)&&u.uc_mcontext.regs[16]==0x123456789abcdef0ull);
 assert(t1957_emulate(&u,0xd28d3510)&&u.uc_mcontext.regs[16]==0x69a8);
 assert(t1957_emulate(&u,0x52800096)&&u.uc_mcontext.regs[22]==4);
 assert(u.uc_mcontext.pstate==0xa0000000&&!t1957_emulate(&u,0xd5033bbf));
 t1948_done=0;setenv("ME1_PAD_SCRIPT","3-3.3:0x4000",1);memcpy(guest+0x1002c,"BIOA_PRO00",11);probe(guest,0x3000,1);assert(t1948_done&&!*getenv("ME1_PAD_SCRIPT"));

 /* BIOA and a short-lived Normandy decode must not terminate observation. */
 t1957_neutral=100;for(int k=0;k<200;k++)t1966_check_stability();
 memcpy(guest+0x1002c,"MapNOR01",9);for(int k=0;k<200;k++)t1966_check_stability();
 memcpy(guest+0x1002c,"BIOA_PRO00",11);t1966_check_stability();
 for(int duration=29;duration<=30;duration++){
  pid_t stable_child=fork();assert(stable_child>=0);if(!stable_child){
   memcpy(guest+0x1002c,"MapNOR01",9);t1966_check_stability();simulated_time+=duration;t1966_check_stability();_exit(98);
  }
  int stable_status;assert(waitpid(stable_child,&stable_status,0)==stable_child);assert(WIFEXITED(stable_status)&&WEXITSTATUS(stable_status)==(duration==29?98:0));
 }
 /* Direct handler comparisons verify every integer register, SP and NZCV. */
 uint32_t ops[]={0xaa0f03f0,0xd28d3510,0x52800096};
 for(unsigned k=0;k<3;k++)for(unsigned flags=0;flags<16;flags++){
  ucontext_t before={0},after;for(int j=0;j<31;j++)before.uc_mcontext.regs[j]=0x1234000000000000ull+j;
  before.uc_mcontext.regs[28]=(uintptr_t)guest;before.uc_mcontext.pc=t1957_sites[0].pc;before.uc_mcontext.sp=0x98765000;before.uc_mcontext.pstate=(uint64_t)flags<<28;
  t1957_sites[0].original=ops[k];after=before;t1948_trap(SIGTRAP,0,&after);
  unsigned rd=ops[k]&31;before.uc_mcontext.regs[rd]=after.uc_mcontext.regs[rd];before.uc_mcontext.pc+=4;
  assert(!memcmp(&before.uc_mcontext,&after.uc_mcontext,sizeof before.uc_mcontext));
 }
 ucontext_t before={0},after;for(int j=0;j<31;j++)before.uc_mcontext.regs[j]=j+555;
 before.uc_mcontext.regs[28]=(uintptr_t)guest;before.uc_mcontext.regs[26]=0x3000;before.uc_mcontext.regs[19]=0;before.uc_mcontext.pc=t1948_pc;before.uc_mcontext.pstate=0xf0000000;before.uc_mcontext.sp=0x98765000;
 after=before;t1948_trap(SIGTRAP,0,&after);assert(after.uc_mcontext.regs[16]==123);before.uc_mcontext.regs[16]=123;before.uc_mcontext.pc+=4;assert(!memcmp(&before.uc_mcontext,&after.uc_mcontext,sizeof before.uc_mcontext));
 /* Real unexpected BRK plus injected base/opcode errors retain rejection exits. */
 for(int k=0;k<4;k++){
  pid_t child=fork();assert(child>=0);if(!child){
   if(k==0){__asm__ volatile("brk #77");_exit(99);}
   ucontext_t bad={0};bad.uc_mcontext.pc=k==1?t1948_pc:t1957_sites[0].pc;
   bad.uc_mcontext.regs[28]=k==3?(uintptr_t)guest:0;
   if(k==3)t1957_sites[0].original=0xd5033bbf;
   t1948_trap(SIGTRAP,0,&bad);_exit(99);
  }
  int status;assert(waitpid(child,&status,0)==child);assert(WIFEXITED(status));assert(WEXITSTATUS(status)==(k<2?148:k==2?154:155));
 }
 puts("PASS_T1957: real BRK rejection; base/opcode guards; all integer registers SP PC NZCV preserved across MOVZ/MOV/LDR; real signal NZCV replay");
 puts("PASS_QEMU: FName ASCII/UTF16/suffix; null/range/unreadable/cycle/length; exact trap fail+success and LDR replay; entrymenu continues; only successful Normandy disables script");return 0;
}
