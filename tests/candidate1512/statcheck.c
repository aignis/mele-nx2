#define _GNU_SOURCE
#include <sys/mman.h>
#include <ucontext.h>
#include <signal.h>
#include <unistd.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <dlfcn.h>
#include <assert.h>
#include <setjmp.h>
#include "lift_savedata.h"
static ucontext_t launch;static void enter(int sig,siginfo_t*si,void*ctx){(void)sig;(void)si;ucontext_t*c=ctx;for(int i=0;i<=REG_RIP;i++)c->uc_mcontext.gregs[i]=launch.uc_mcontext.gregs[i];c->uc_mcontext.gregs[REG_EFL]|=0x100;}
static sigjmp_buf done;static unsigned stats,opens,reads,closes;static int missing;
static void step(int sig,siginfo_t*si,void*ctx){(void)sig;(void)si;ucontext_t*c=ctx;if(c->uc_mcontext.gregs[REG_RIP]==0x1620a01){c->uc_mcontext.gregs[REG_EFL]&=~0x100;siglongjmp(done,1);}}
static uint8_t g[2*1024*1024];static uint64_t guard=0x5e150200aabbccdd;
static void crash(int sig,siginfo_t*si,void*ctx){ucontext_t*c=ctx;dprintf(2,"NATIVE_STOP signal=%d pc=0x%llx address=%p\n",sig,(unsigned long long)c->uc_mcontext.gregs[REG_RIP],si->si_addr);_exit(42);}
__attribute__((noreturn)) static void unsupported(void){const char*name;__asm__("mov %%r10,%0":"=r"(name));dprintf(2,"NATIVE_STOP missing_import=%s caller=%p\n",name,__builtin_return_address(0));_exit(43);}
static size_t wlen16(const uint16_t*p){size_t n=0;while(p[n])n++;return n;}
static void p32(int p,uint32_t v){memcpy(g+p,&v,4);}static void p64(int p,uint64_t v){memcpy(g+p,&v,8);}
static uint64_t call(const char*n,uint64_t x,uint64_t y,uint64_t z){uint64_t a[38]={0},r=~0ull;a[5]=x;a[4]=y;a[3]=z;assert(lift_savedata_hle(n,a,g,sizeof g,&r));return r;}
static int32_t kstat(const char*p,void*out){strcpy((char*)g+1000,p);uint64_t r=call("sceKernelStat",1000,3000,0);memcpy(out,g+3000,120);stats++;printf("READER Stat rc=%#x\n",(unsigned)r);return r;}
static int32_t kopen(const char*p,int flags,int perm){(void)perm;strcpy((char*)g+1000,p);opens++;return call("sceKernelOpen",1000,flags,0);}
static int64_t kread(int fd,void*p,size_t n){assert(n<512000);uint64_t r=call("sceKernelRead",fd,30000,n);if((int64_t)r>=0&&r<=n)memcpy(p,g+30000,r);reads++;return r;}
static int kclose(int fd){closes++;return call("sceKernelClose",fd,0,0);}
struct Import {uint64_t slot;const char*name;};
static const struct Import imports[]={{0,0}};
int main(int argc,char**argv){assert(argc==3||argc==4);setbuf(stdout,NULL);struct sigaction act={0};act.sa_sigaction=crash;act.sa_flags=SA_SIGINFO;sigaction(SIGSEGV,&act,0);sigaction(SIGILL,&act,0);sigaction(SIGBUS,&act,0);sigaction(SIGALRM,&act,0);alarm(45);
 assert(!lift_savedata_set_root(argv[2]));assert(!call("sceSaveDataInitialize3",0,0,0));p32(1200,268435457);p32(1224,3);p32(1228,1);p64(1308,8192);p32(1316,1024);p64(1324,65536);p64(1332,1500000);assert(!call("sceSaveDataDirNameSearch",1200,1300,0)&&!strcmp((char*)g+8192,"M1.GamerProfile"));
 strcpy((char*)g+512,"M1.GamerProfile");p32(128,268435457);p64(136,512);p64(144,161);p32(152,1);assert(!call("sceSaveDataMount2",128,256,0));strcpy((char*)g+1000,"/savedata0/GamerProfile.ps4sav");
 const char*mode=argc==4?argv[3]:"real";
 missing=!strcmp(mode,"absent");uint64_t file_size=2250;if(!missing){assert(!call("sceKernelStat",1000,3000,0));memcpy(&file_size,g+3072,8);}
 assert(file_size==(!strcmp(mode,"truncated")?11:2250)||!strcmp(mode,"absent"));
 puts("STAT mounted=RO ABI=120 size_offset=72");

 uint64_t a[38]={0},r=0xfeedface;a[5]=1000;a[4]=3000;
 memset(g+2999,0xa5,122);assert(!call("sceKernelStat",1000,3000,0));assert(g[2999]==0xa5&&g[3120]==0xa5);
 uint16_t modebits;memcpy(&modebits,g+3008,2);assert(modebits==0100555);assert(g[3010]==1);assert(!call("sceKernelStat",1000,3000,0));
 assert(call("sceKernelStat",1000,sizeof(g)-119,0)==0x8002000e);assert(call("sceKernelStat",1000,0,0)==0x8002000e);
 assert(call("sceKernelOpen",1000,1,0)==0x8002000d);
#ifndef __SWITCH__
 strcpy((char*)g+1000,"/savedata0/link");assert(call("sceKernelStat",1000,3000,0)==0x8002000d);
#endif
 strcpy((char*)g+1000,"/savedata0/no-file");assert(call("sceKernelStat",1000,3000,0)==0x80020002);for(int i=0;i<120;i++)assert(!g[3000+i]);
 strcpy((char*)g+1000,"/savedata0/GamerProfile.ps4sav/child");assert(call("sceKernelStat",1000,3000,0)==0x80020014);
 strcpy((char*)g+1000,"/savedata0/../escape");assert(call("sceKernelStat",1000,3000,0)==0x8002000d);
 strcpy((char*)g+1000,"/savedata01/file");assert(!lift_savedata_hle("sceKernelStat",a,g,sizeof g,&r)&&r==0xfeedface);
 strcpy((char*)g+1000,"/savedata0");assert(!call("sceKernelStat",1000,3000,0));memcpy(&modebits,g+3008,2);assert(modebits==0040777);memcpy(&file_size,g+3072,8);assert(file_size==65536);
 assert(!call("sceSaveDataUmount",256,0,0));assert(call("sceKernelStat",1000,3000,0)==0x80020002);
 puts("STAT_CHECK PASS ABI sentinels RO size missing invalid-pointer namespace traversal ENOTDIR unmounted directory");return 0;
}
