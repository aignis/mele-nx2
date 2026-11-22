// Native original x86 bytes versus emitted AArch64, using one shared input generator.
// The executable-byte oracle pattern is reused from chunk/whole_function.c.
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "cases.h"
#ifdef _WIN32
#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#define ABI __attribute__((sysv_abi))
#else
#include "guest_context.h"
#define ABI
extern uint64_t (*pfof_functions[])(uint64_t,uint64_t,uint64_t,uint64_t*,uint64_t);
#endif
typedef uint64_t(ABI *NativeFn)(uint64_t,uint64_t,uint64_t,uint64_t*);
static uint64_t memory[512] __attribute__((aligned(64)));
int main(int argc,char **argv){if(argc!=2)return 2;FILE *out=fopen(argv[1],"wb");if(!out)return 3;
static const uint64_t av[16]={0x7f,0x80,0x7fff,0x8000,0x7fffffff,0x80000000,0x7fffffffffffffffULL,0x8000000000000000ULL,0,~0ULL,0xff,0xffff,0x100,0x10000,0x100000000ULL,0x123456789abcdef0ULL};
static const uint64_t counts[8]={0,1,7,8,15,16,31,63};
#ifdef _WIN32
uint8_t *program=VirtualAlloc(0,4096,MEM_RESERVE|MEM_COMMIT,PAGE_EXECUTE_READWRITE);if(!program)return 4;
#else
LiftGuestContext cpu;lift_guest_context_activate(&cpu);
#endif
for(unsigned k=0;k<CASE_COUNT;k++)for(unsigned t=0;t<16;t++){
 for(unsigned j=0;j<512;j++)memory[j]=av[(t+j)%16]^(0x101010101010101ULL*j);
 uint64_t initial=0x202|((uint64_t)(t&1)<<0)|((uint64_t)((t>>1)&1)<<2)|((uint64_t)((t>>2)&1)<<4)|((uint64_t)((t>>3)&1)<<11);
 uint64_t flags;
#ifdef _WIN32
 /* Preserve SysV RBX, pin RAX/RBX/RDI/RSI/RCX exactly like the ARM adapter.
    SSE seeds preserve RFLAGS. POPFQ receives only ordinary user arithmetic bits. */
 const uint8_t prefix[]={0x53,0x48,0x89,0xf8,0x48,0x89,0xf3,0x48,0x89,0xcf,0x48,0x89,0xd1,0x48,0x8d,0x77,0x10,0x49,0x89,0xf9,0xdb,0xe3,0x66,0x0f,0xef,0xc0,0x66,0x0f,0x76,0xc9,0x68};
 unsigned p=0;memcpy(program,prefix,sizeof prefix);p+=sizeof prefix;uint32_t f=initial;memcpy(program+p,&f,4);p+=4;program[p++]=0x9d;
 memcpy(program+p,cases[k].bytes,cases[k].size);p+=cases[k].size;
 const uint8_t suffix[]={0x49,0x89,0x81,0xf0,0x0f,0,0,0x9c,0x58,0x5b,0xc3};memcpy(program+p,suffix,sizeof suffix);
 flags=((NativeFn)program)(av[t],av[(t+7)%16],counts[t%8],memory);
#else
 lift_guest_context_reset(&cpu);cpu.pf=initial>>2&1;cpu.af=initial>>4&1;
 flags=pfof_functions[k](av[t],av[(t+7)%16],counts[t%8],memory,initial);
#endif
 struct {uint32_t test,trial;uint64_t flags,mem,rax;} record={k,t,flags,memory[0],memory[510]};
 if(fwrite(&record,sizeof record,1,out)!=1)return 5;
}
if(fclose(out))return 6;
printf("FLAG_PRODUCERS_EXECUTED cases=%u trials=16\n",CASE_COUNT);return 0;}
