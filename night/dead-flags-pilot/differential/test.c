
#define _GNU_SOURCE
#include <sys/mman.h>
#include <signal.h>
#include <ucontext.h>
#include <stdio.h>
#include <stdint.h>
#include <string.h>
struct State{uint64_t r[16];uint8_t v[32][16];uint64_t flags;}state;
uint64_t host_sp,entry_pc,which_case,hit_pc,observed;uint8_t context[4096],memory[4096];extern void run_case(void);
#ifndef __aarch64__
extern void capture_native(void);
static void trap(int sig,siginfo_t*info,void*v){ucontext_t*u=v;hit_pc=u->uc_mcontext.gregs[REG_RIP]-1;u->uc_mcontext.gregs[REG_RIP]=(uintptr_t)capture_native;}
#endif
static uint64_t entries[]={0x7ccdd,0x7d039,0x7d411,0x7d4c4,0x7d6e9,0x7d7a0,0x7dccc,0x7de74,0x7e1fe,0x7ea8f,0x7f1f3,0x7fc82,0x80b5b,0x812f2},stops[]={0x7cce2,0x7d040,0x7d416,0x7d4c9,0x7d6ee,0x7d7a5,0x7dcd3,0x7de7b,0x7e204,0x7ea96,0x7f1f9,0x7fc89,0x80b60,0x812f9};
static uint64_t seed=0x1783;static uint64_t rnd(void){seed^=seed<<13;seed^=seed>>7;return seed^=seed<<17;}
int main(int argc,char**argv){if(argc!=3)return 1;
#ifndef __aarch64__
FILE*f=fopen(argv[1],"rb");if(!f)return 2;fseek(f,0,SEEK_END);size_t n=ftell(f);rewind(f);void*p=mmap((void*)0x10000,n-0x10000,7,MAP_PRIVATE|MAP_ANONYMOUS|MAP_FIXED,-1,0);if(p==MAP_FAILED)return 3;fseek(f,0x10000,SEEK_SET);if(fread(p,1,n-0x10000,f)!=n-0x10000)return 4;fclose(f);
struct sigaction sa={0};sa.sa_sigaction=trap;sa.sa_flags=SA_SIGINFO;sigaction(SIGTRAP,&sa,0);for(int i=0;i<14;i++)*(uint8_t*)stops[i]=0xcc;
#endif
if(mmap((void*)0x30000000,0x40000,3,MAP_PRIVATE|MAP_ANONYMOUS|MAP_FIXED,-1,0)==MAP_FAILED)return 5;
uint64_t edges[]={0,1,3,4,7,8,0x7fffffffull,0x80000000ull,0xffffffffull,0x7fffffffffffffffull,0x8000000000000000ull,UINT64_MAX};
FILE*out=fopen(argv[2],"wb");if(!out)return 6;
for(int k=0;k<14;k++)for(int flags=0;flags<16;flags++)for(int v=0;v<44;v++){
memset(&state,0,sizeof state);memset(context,0xa5,sizeof context);memset(memory,0x5a,sizeof memory);for(int j=0;j<16;j++)state.r[j]=v<12?edges[(v+j)%12]:rnd();for(int j=0;j<32;j++)for(int z=0;z<16;z++)state.v[j][z]=(uint8_t)(j*9+z+v+flags);state.r[4]=0x30017800;which_case=k;entry_pc=entries[k];hit_pc=0;observed=0;
#ifdef __aarch64__
state.flags=(uint64_t)flags<<28;
#else
state.flags=2|(((flags>>1)&1)^1)|(((flags>>2)&1)<<6)|(((flags>>3)&1)<<7)|((flags&1)<<11);
#endif
run_case();
#ifdef __aarch64__
uint64_t nz=state.flags;state.flags=(((nz>>29)&1)^1)|(((nz>>30)&1)<<6)|(((nz>>31)&1)<<7)|(((nz>>28)&1)<<11);
#else
state.flags&=0x8c1;
#endif
fwrite(&state,1,sizeof state,out);fwrite(&hit_pc,1,8,out);fwrite(context,1,sizeof context,out);fwrite(memory,1,sizeof memory,out);
}fclose(out);return 0;}
