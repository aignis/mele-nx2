
#define _GNU_SOURCE
#include <sys/mman.h>
#include <signal.h>
#include <ucontext.h>
#include <stdio.h>
#include <stdint.h>
#include <string.h>
struct State{uint64_t r[16];uint8_t v[32][16];uint64_t flags;}state;
uint64_t host_sp,entry_pc,which_case,hit_pc;uint8_t context[4096];extern void run_case(void);
#ifndef __aarch64__
extern void capture_native(void);
static void trap(int sig,siginfo_t*info,void*v){ucontext_t*u=v;hit_pc=u->uc_mcontext.gregs[REG_RIP]-1;u->uc_mcontext.gregs[REG_RIP]=(uintptr_t)capture_native;}
#endif
int main(int argc,char**argv){if(argc!=3)return 1;FILE*f=fopen(argv[1],"rb");if(!f)return 2;fseek(f,0,SEEK_END);size_t n=ftell(f);rewind(f);void*p=mmap((void*)0x10000,n-0x10000,7,MAP_PRIVATE|MAP_ANONYMOUS|MAP_FIXED,-1,0);if(p==MAP_FAILED)return 3;fseek(f,0x10000,SEEK_SET);if(fread(p,1,n-0x10000,f)!=n-0x10000)return 4;fclose(f);if(mmap((void*)0x30000000,0x40000,3,MAP_PRIVATE|MAP_ANONYMOUS|MAP_FIXED,-1,0)==MAP_FAILED)return 5;
#ifndef __aarch64__
struct sigaction sa={0};sa.sa_sigaction=trap;sa.sa_flags=SA_SIGINFO;sigaction(SIGTRAP,&sa,0);
uintptr_t stops[]={0x7e597,0x7e5b9,0x7e5ca,0x7e5ea,0x7e602,0x7e61a,0x7e5b2,0x7f09a,0x7f0bd,0x7f0ce,0x7f0ef,0x7f108,0x7f120,0x7f0b6};for(int i=0;i<14;i++)*(uint8_t*)stops[i]=0xcc;
#endif
FILE*out=fopen(argv[2],"wb");if(!out)return 6;for(int k=0;k<64;k++){memset(&state,0,sizeof state);memset(context,0,sizeof context);for(int j=0;j<16;j++)state.r[j]=0x1234500000000000ull+j*0x102030405ull+k;for(int j=0;j<32;j++)for(int z=0;z<16;z++)state.v[j][z]=(uint8_t)(j*9+z+k);state.r[3]=(k%8==7)?UINT64_MAX:k%8;state.r[4]=0x30017800;state.r[5]=0x30018000;which_case=(k/8)%2;entry_pc=which_case?0x7f07a:0x7e578;hit_pc=0;run_case();
#ifdef __aarch64__
uint64_t nz=state.flags;state.flags=(((nz>>29)&1)^1)|(((nz>>30)&1)<<6)|(((nz>>31)&1)<<7)|(((nz>>28)&1)<<11);
#else
state.flags&=0x8c1;
#endif
fwrite(&state,1,sizeof state,out);fwrite(&hit_pc,1,8,out);}fclose(out);return 0;}
