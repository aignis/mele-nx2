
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
static uint64_t entries[]={131072,131328,131584,131840,132096,132352,132608,132864,133120,133376,133632,133888,134144,134400,134656,134912,135168,135424,135680,135936,136192,136448,136704,136960,137216,137472,137728,137984,138240,138496,138752,139008,139264,139520,139776,140032,140288,140544,140800,141056,141312,141568,141824,142080,142336,142592,142848,143104,143360,143616,143872,144128,144384,144640,144896,145152,145408,145664,145920,146176,146432,146688,146944,147200,147456,147712,147968,148224,148480,148736,148992,149248,149504,149760,150016,150272,150528,150784,151040,151296,151552,151808,152064,152320},stops[]={131081,131337,131594,131849,132105,132362,132617,132873,133130,133385,133641,133901,134153,134409,134666,134921,135177,135434,135689,135945,136202,136457,136713,136970,137225,137481,137738,137993,138249,138506,138761,139017,139277,139529,139785,140042,140297,140553,140810,141065,141321,141578,141835,142091,142348,142603,142859,143116,143371,143627,143884,144139,144395,144655,144907,145163,145420,145675,145931,146188,146443,146699,146956,147211,147467,147724,147979,148235,148492,148747,149003,149260,149515,149771,150031,150283,150539,150796,151051,151307,151564,151819,152075,152332};
static uint64_t seed=0x1783;static uint64_t rnd(void){seed^=seed<<13;seed^=seed>>7;return seed^=seed<<17;}
int main(int argc,char**argv){if(argc!=3)return 1;
#ifndef __aarch64__
FILE*f=fopen(argv[1],"rb");if(!f)return 2;fseek(f,0,SEEK_END);size_t n=ftell(f);rewind(f);void*p=mmap((void*)0x10000,n-0x10000,7,MAP_PRIVATE|MAP_ANONYMOUS|MAP_FIXED,-1,0);if(p==MAP_FAILED)return 3;fseek(f,0x10000,SEEK_SET);if(fread(p,1,n-0x10000,f)!=n-0x10000)return 4;fclose(f);
struct sigaction sa={0};sa.sa_sigaction=trap;sa.sa_flags=SA_SIGINFO;sigaction(SIGTRAP,&sa,0);for(int i=0;i<84;i++)*(uint8_t*)stops[i]=0xcc;
#endif
if(mmap((void*)0x30000000,0x40000,3,MAP_PRIVATE|MAP_ANONYMOUS|MAP_FIXED,-1,0)==MAP_FAILED)return 5;
uint64_t edges[]={0,1,3,4,7,8,0x7fffffffull,0x80000000ull,0xffffffffull,0x7fffffffffffffffull,0x8000000000000000ull,UINT64_MAX};
FILE*out=fopen(argv[2],"wb");if(!out)return 6;
for(int k=0;k<84;k++)for(int flags=0;flags<16;flags++)for(int v=0;v<44;v++){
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
